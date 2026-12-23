"""JUNGLE floor and the storey above it."""
import math
import bmesh
from mathutils import Matrix, Vector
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
    for o in objs: o.matrix_basis = Matrix.Rotation(k * math.pi / 2, 4, "Z") @ o.matrix_basis


LEAF = [(0, 0), (.42, .35), (.36, .7), (0, 1.1), (-.36, .7), (-.42, .35)]


def leaf(p, at, size, color, rot=(0, 0, 0), depth=.25, **kw):
    """Fat leaf that grows up from `at` before it is turned."""
    return p.plate([(x * size, z * size) for x, z in LEAF], depth, at, color, rot=rot, bevel=0, **kw)


def blob(r, n, seed, squash=1):
    """Wobbly round outline."""
    return [(r * (1 + .16 * math.sin(seed + k * 2.4)) * math.cos(2 * math.pi * k / n),
             r * squash * (1 + .16 * math.sin(seed + k * 2.4)) * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---- floor: mown grass with darker patches and a path of log slices, on earth and logs
p = Piece("JungleSlab", budget=1800)
p.box((26.1, 26.1, .5), (13.05, -13.05, -.31), "lettuce", bevel=0, shade=False)
for x, y, r, s, k in ((8.5, -16.5, 3.4, 0, .8), (20.5, -5, 3.3, 2, 1), (16.3, -22, 3.2, 4, .8), (3.6, -23, 2.4, 1, 1), (12.2, -5, 2.4, 3, 1.1), (22.6, -15.6, 2.5, 5, 1.2)):
    p.plate(blob(r, 10, s, k), .2, (x, y, -.1), "green", rot=(-90, 0, 0), bevel=0, shade=False)
for x, y, r in ((7.2, -9.2, 1.7), (11.2, -11.5, 1.45), (15.2, -14.2, 1.75), (19.4, -18.2, 1.5), (22.6, -22.2, 1.8)):
    p.cyl(r, .2, (x, y, -.12), "crust", sides=11, bevel=0, shade=False)
    p.cyl(r - .35, .2, (x, y, -.07), "tan", sides=11, bevel=0, shade=False)
    p.cyl(r * .42, .2, (x + .1, y, .0 - .02), "bread", sides=8, bevel=0, shade=False)
for x, y, c in ((4.6, -14, "white"), (17.6, -9, "hotpink"), (10.4, -21.8, "yellow"), (23.6, -9.8, "white"), (13.2, -17.6, "hotpink")):      # flat flowers
    p.plate([((.85 if k % 2 == 0 else .4) * math.cos(k * math.pi / 5), (.85 if k % 2 == 0 else .4) * math.sin(k * math.pi / 5)) for k in range(10)], .2, (x, y, -.05), c, rot=(-90, 0, 0), bevel=0, shade=False)
hazard(p)
p.box((27.4, 27.4, 1.9), (13.7, -13.7, -1.5), "brown", bevel=0)
drop = [1.5, .8, 1.9, 1.0, 1.4, 2.1, .9, 1.6, 1.1, 1.8, .8, 1.3]
for turn in (0, 1):                                                            # grass hanging over the edge
    top = [(0, 0)]; n = len(drop); w = 28 / n
    for k in range(n): top += [(k * w + w * .5, -drop[(k * (5 if turn else 1) + turn) % n]), ((k + 1) * w, -.35)]
    out = [(28, .5), (0, .5)] + [(x, z) for x, z in top[:-1]] + [(28, -.35)]
    if turn: p.plate([(-x, z) for x, z in out], .5, (28.05, 0, -.95), "green", rot=(0, 0, 90), bevel=0)
    else: p.plate(out, .5, (0, -28.05, -.95), "green", bevel=0)
p.cyl(.82, 28.2, (14.1, -27.4, -2.55), "wood", rot=(0, 90, 0), sides=8, bevel=0)
p.cyl(.82, 26.8, (27.4, -13.4, -2.55), "wood", rot=(90, 0, 0), sides=8, bevel=0)
p.cyl(.55, .3, (28.2, -27.4, -2.55), "tan", rot=(0, 90, 0), sides=8, bevel=0)
for k in range(3): p.cyl(.75, 26.6, (13.3, -5 - k * 8, -2.5), "crust", rot=(0, 90, 0), sides=6, bevel=0)                   # logs seen from below
for k, (t, L) in enumerate(((3.6, 3.4), (10.8, 6.3), (17.6, 2.6), (24.2, 5.0))):                                          # vines
    for turn in (0, 1):
        l = [2.7, 4.7, 6.2, 3.2][k] if turn else L
        q = lambda u, z, d=0: (28.0 + d, -u, z) if turn else (u, -28.0 - d, z)
        c = "darkgreen" if (k + turn) % 2 else "forest"
        p.tube([q(t, -2), q(t + .35, -2.4 - l * .4), q(t - .3, -2.4 - l * .75), q(t + .1, -2.4 - l)], [.4, .36, .32, .18], color=c, sides=5, steps=1)
        for j in range(2 + (l > 4)):
            s = 1 if j % 2 else -1
            leaf(p, q(t + s * .15, -3.1 - j * 1.55), 1.6, "green" if j % 2 else "lime", rot=(0, s * 125, 90 if turn else 0))
p.tube([(18, -27.9, -2.9), (19.5, -27.9, -5), (22, -27.9, -5.1), (23.6, -27.9, -2.9)], .25, color="darkgreen", sides=5, steps=2)
p.plate([(.95 * (1 if k % 2 == 0 else .5) * math.cos(k * math.pi / 5 + .3), .95 * (1 if k % 2 == 0 else .5) * math.sin(k * math.pi / 5 + .3)) for k in range(10)], .3, (20.8, -28.15, -5.2), "hotpink", bevel=0)
p.ball(.7, (20.8, -28.2, -5.2), "yellow", detail=1)
p.cull(lambda c, n: abs(n.z) < .1 and c.z > -.7 and c.x < 25.9 and c.y > -25.9)
p.cull(lambda c, n: n.z < -.9 and c.z > -.7)
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.6 and n.z > .5)
p.cull(lambda c, n: (c.x < .02 and n.x < -.9) or (c.y > -.02 and n.y > .9))
p.finish()

# ---- core: a giant hollow tree somebody moved into
p = Piece("JungleCore", budget=900)
out = []
for k in range(4):                                                             # bark: a square trunk with ridges
    for x, d in ((-4.0, 4.0), (-3.6, 4.7), (-3.0, 4.25), (-1.9, 4.7), (-1.2, 4.3), (.2, 4.65), (.7, 4.2), (1.9, 4.7), (2.7, 4.3), (3.4, 4.7)):
        a = R(90 * k); y = -d
        out.append((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)))
p.plate(out, 20, (0, 0, 10), "crust", rot=(90, 0, 0), bevel=0, smooth=0)
S = [p.box((6.8, .6, 10.8), (0, -4.52, 10), "tan", bevel=0),
     p.box((5.4, .2, 9.4), (0, -4.78, 10), "amber", glow=True, bevel=0),
     p.box((.5, .4, 9.6), (.1, -4.8, 10), "tan", rot=(0, 2, 0), bevel=0), p.box((5.6, .4, .5), (0, -4.8, 10.6), "tan", rot=(0, -3, 0), bevel=0),
     p.box((7.4, .9, .8), (0, -4.6, 4.4), "wood", rot=(0, 2, 0), bevel=0),
     p.tube([(-4.3, -4.3, .04), (-4.0, -4.5, 5), (-4.45, -4.15, 10), (-4.05, -4.45, 15), (-4.3, -4.3, 19.96)], .5, color="darkgreen", sides=5, steps=1)]
S.append(p.plate([(-3.7, 14.3), (-2.9, 14.9), (-2.1, 13.6), (-1.1, 14.8), (.1, 13.9), (1.0, 14.9), (2.3, 13.3), (2.9, 14.8), (3.8, 14.2),
                  (3.6, 16.0), (2.5, 16.4), (2.0, 17.5), (.8, 17.1), (-.4, 18.0), (-1.5, 17.0), (-2.7, 17.2), (-3.7, 15.9)], .8, (0, -4.66, 0), "green", bevel=0))
p.spin(4, *S)
for k in range(4):
    if k % 2:
        side(k, p.box((2.4, .25, 4.2), (-1.4, -4.815, 7.8), "darkbrown", bevel=0))
        side(k, p.cyl(1.1, .8, (1.9, -3.92, 3.0), "red", top=.5, sides=8, bevel=0), p.cyl(.4, 1.1, (1.9, -4.55, 2.2), "cream", sides=6, bevel=0))
    else:
        side(k, p.box((2.4, .25, 4.0), (1.5, -4.815, 12.9), "darkbrown", bevel=0))
        side(k, p.cyl(1.3, .7, (-1.6, -4.5, 2.2), "wood", rot=(90, 0, 0), sides=8, bevel=0), p.cyl(.75, .7, (-1.55, -4.6, 2.25), "darkbrown", rot=(90, 0, 0), sides=7, bevel=0))
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 19.95))
p.cull(lambda c, n: (abs(c.y) > 4 and abs(c.x) < 3.4 and n.y * c.y < 0 and abs(n.y) > .9) or (abs(c.x) > 4 and abs(c.y) < 3.4 and n.x * c.x < 0 and abs(n.x) > .9))
p.finish()

# ---- column: one enormous bamboo cane
p = Piece("JungleColumn", budget=300)
for z in (0, 5, 10): p.cyl(1.55, 5, (0, 0, z + 2.5), "lime", top=1.35, sides=10, bevel=0)
for z in (.05, 4.8, 9.8): p.lathe([(1.35, z), (1.85, z + .3), (1.35, z + .8)], color="darkgreen", rot=(0, 0, 18), sides=10)
for z, a in ((5.4, 20), (10.4, 200)):
    for d in (-28, 28): leaf(p, (1.35 * math.cos(R(a)), 1.35 * math.sin(R(a)), z), 1.9, "green", rot=(-14, d, a + 90), depth=.3)
p.cull(lambda c, n: abs(n.z) > .95)
p.finish()

# ---- truss: two jungle vines knotted together under a huge flower, over a log
p = Piece("JungleTruss", budget=800)
p.cyl(.85, 47.4, (0, 0, .85), "wood", rot=(0, 90, 0), sides=8, bevel=0)
for x in (-15, 15): p.cyl(.89, 1.6, (x, 0, .89), "tan", rot=(0, 90, 0), sides=8, bevel=0)
for s, y in ((1, -.1), (-1, .1)):
    path = [(s * -23.1, y, 2), (s * -16, y, 5.2), (s * -8, y, 11.6), (0, y, 15.5), (s * 8, y, 19.4), (s * 16, y, 25.6), (s * 23.1, y, 29.3)]
    p.tube(path, [.79, .79, .75, .45, .75, .79, .79], color="darkgreen" if s > 0 else "forest", sides=6, steps=2)
    for k, (x, z, r) in enumerate(((-19.5, 3.6, -20), (-13.5, 7, 150), (-7.5, 12, 160), (7.5, 19, -20), (13.5, 24, 150), (18.2, 27.3, 165))):
        leaf(p, (s * x, y, z), 4.3 if k < 5 else 3.6, ("lime", "green")[k % 2], rot=(0, s * r, 0), depth=.5)
p.plate([(r * math.cos(R(a)), r * math.sin(R(a))) for k in range(6) for a, r in ((k * 60 - 17, 5.0), (k * 60 + 17, 5.0), (k * 60 + 30, 2.6))], 1.3, (0, 0, 15.5), "hotpink", bevel=0)
p.cyl(2.5, 1.5, (0, 0, 15.5), "blush", rot=(90, 0, 0), sides=10, bevel=0)
p.cyl(1.5, 1.75, (0, 0, 15.5), "yellow", rot=(90, 0, 0), sides=10, bevel=0)
p.finish()

# ---- A: palm tree with a monkey that got to the banana first
p = Piece("JungleDecorA", budget=1600)
spine = [(-.9, .9, .25), (-.5, .9, 2.6), (.2, .9, 5.2), (.75, .8, 7.8), (.7, .7, 10.4)]
for k in range(5):                                                             # trunk of stacked cups
    a, b = Vector(spine[k]), Vector(spine[min(k + 1, 4)]) if k < 4 else Vector(spine[4]) + Vector((0, 0, .9))
    d = b - a; r = d.to_track_quat("Z", "Y").to_euler()
    p.cyl(.92 - k * .06, d.length + .35, (a + b) / 2 + Vector((0, 0, .12)), "bread" if k % 2 else "wood", top=1.2 - k * .08, rot=[math.degrees(v) for v in r], sides=8, bevel=0)
p.lathe([(2.1, 0), (1.9, .45), (1.2, .85), (0, .95)], (-.7, .9, 0), "green", sides=8)
top = Vector((.7, .6, 11.2))
for k in range(7):                                                             # fronds: folded, bent, notched
    a = R(k * 360 / 7 + 12); L = 1 if k % 2 else .92
    rad, tan = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    reach = min((3.42 - s * c0) / abs(c1) for s, c0, c1 in ((1 if rad.x > 0 else -1, top.x, rad.x), (1 if rad.y > 0 else -1, top.y, rad.y)) if abs(c1) > .3)
    reach = min(reach, 3.7) * .93
    bm = bmesh.new(); rows = []
    for u, z, w in ((0, .3, .35), (.35, 1.15, 1.0), (.75, .55, 1.05), (1.0, -1.5 * L, .12)):
        c = top + rad * reach * u + Vector((0, 0, z))
        rows.append([bm.verts.new(c - tan * w - Vector((0, 0, .45 * w))), bm.verts.new(c), bm.verts.new(c + tan * w - Vector((0, 0, .45 * w))), bm.verts.new(c - Vector((0, 0, .35)))])
    for r0, r1 in zip(rows, rows[1:]):
        for i in range(4): bm.faces.new((r0[i], r0[(i + 1) % 4], r1[(i + 1) % 4], r1[i]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="green" if k % 2 else "darkgreen", smooth=0)
for x, y in ((.35, -.45),): p.ball(1.4, (x, y, 10.4), "darkbrown", detail=2)
MX, MZ = -.35, 6.3                                                             # the monkey
p.ball((2.2, 1.7, 2.5), (MX + .2, -.7, MZ - 2.1), "brown", detail=2); p.ball((1.5, .8, 1.7), (MX + .15, -1.35, MZ - 2.1), "skin", detail=2)
head = p.lathe([(0, -1.4), (.95, -1.15), (1.45, -.5), (1.55, .1), (1.3, .8), (.75, 1.25), (0, 1.4)], (0, 0, 0), "brown", sides=11, smooth=80)
head.matrix_basis = Matrix.Translation((MX, -1.1, MZ + .4)) @ Matrix.Diagonal((1, .8, 1, 1))
for s in (-1, 1): p.cyl(.75, .5, (MX + s * 1.6, -1.0, MZ + .5), "brown", rot=(90, 0, 0), sides=9, bevel=0); p.cyl(.45, .5, (MX + s * 1.62, -1.12, MZ + .5), "skin", rot=(90, 0, 0), sides=8, bevel=0)
p.ball((2.3, 1.3, 1.4), (MX, -1.95, MZ - .15), "skin", detail=2)
eyes(p, MX, .55, -2.1, MZ + .9, 1.0, (.7, -.1))
p.tube([(MX - .7, -2.55, MZ - .1), (MX, -2.68, MZ - .5), (MX + .75, -2.5, MZ + .05)], .13, color="darkred", sides=5, steps=2, shade=False)
p.tube([(MX - .3, -1.1, 8.3), (MX - .1, -1.2, 8.7), (MX + .3, -1.2, 8.75)], [.4, .28, .08], color="brown", sides=5, steps=1)
p.tube([(MX + 1.0, -.5, MZ - 1.4), (MX + 2.3, -.3, MZ - 1.0), (1.55, .8, MZ + .3)], [.36, .34, .42], color="brown", sides=5, steps=2)
p.tube([(MX - .7, -.8, MZ - 1.5), (MX - 1.9, -1.2, MZ - 1.6), (MX - 2.2, -1.7, MZ - .3)], [.36, .34, .46], color="brown", sides=5, steps=2)
for s in (-1, 1): p.tube([(MX + .2 + s * .6, -.9, MZ - 2.9), (MX + .2 + s * 1.3, -1.3, MZ - 3.3), (MX + s * .9, .3, MZ - 3.9)], [.4, .36, .42], color="brown", sides=5, steps=2)
p.tube([(MX, .3, MZ - 2.9), (1.4, 1.9, MZ - 3.6), (2.6, 1.4, MZ - 2.8), (2.7, .8, MZ - 1.5), (1.9, .6, MZ - 1.4)], [.25, .24, .22, .2, .18], color="brown", sides=5, steps=2)
B = (MX - 2.25, -1.95, MZ + .1)
p.tube([(B[0] + .1, B[1], B[2] - .9), (B[0] - .25, B[1], B[2] + .2), (B[0] + .05, B[1], B[2] + 1.4), (B[0] + .4, B[1], B[2] + 2.0)], [.2, .5, .46, .18], color="yellow", sides=6, steps=2)
p.cull(lambda c, n: n.z < -.8 and .1 < c.z < 9.5 and (c.x - .1) ** 2 + (c.y - .85) ** 2 < 1.1)
p.hull("cyl", (2.2, 10.6), (.1, .8, 5.3), color="wood"); p.hull("cyl", (6.4, 1.6), (.4, .3, 11.2), color="green"); p.hull("ball", 3, (MX, -1.1, MZ + .2), color="brown")
p.finish()

# ---- B: polite man-eating plant with a bib, knife and fork; a boot is still sticking out
p = Piece("JungleDecorB", budget=1600)
p.lathe([(1.7, 0), (2.3, 1.7), (2.55, 1.7), (2.55, 2.4), (2.0, 2.4)], (0, .5, 0), "terracotta", sides=12, smooth=30)
p.lathe([(1.95, 2.41), (0, 2.75)], (0, .5, 0), "darkbrown", sides=12)
p.tube([(0, .7, 2), (.5, 1.2, 3.8), (.2, 1.5, 5.4), (0, .9, 6.7)], [.75, .62, .6, .8], color="green", sides=7, steps=2)
prof = [(0, 1.75), (1.4, 1.5), (2.45, .8), (2.85, 0), (2.35, -.02), (1.9, .35), (0, .6)]


def jaw(flip, tilt):
    """Half shell hinged at the back; pieces are placed around the hinge."""
    hinge = Matrix.Translation((0, 2.1, 7.7)) @ Matrix.Rotation(R(tilt), 4, "X") @ Matrix.Translation((0, -2.75, 0)) @ Matrix.Diagonal((1, 1, flip, 1))
    parts = [p.lathe(prof[:4], color="purple", sides=14), p.lathe(prof[3:], color="hotpink", sides=14, smooth=50, shade=False)]
    for o in parts:                                                            # drop the lids lathe() puts on open ends
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES"); bm.to_mesh(o.data); bm.free()
    for k in range(7):
        a = R(-90 + (k - 3) * 32)
        parts.append(p.cyl(.45, 1.35, (2.55 * math.cos(a), 2.55 * math.sin(a), -.4), "white", top=.06, rot=(180, 0, 0), sides=4, bevel=0, shade=False))
    for o in parts: o.matrix_basis = hinge @ o.matrix_basis
    return hinge


up = jaw(1, -34); jaw(-1, 14)
n = len(p.pieces); eyes(p, 0, .95, -.7, 2.05, 1.4, (0, -.5))
for s in (-1, 1): p.ball((1.5, 1.0, .8), (s * .95, -.6, 2.6), "darkpurple", rot=(18, s * 14, 0), detail=2)
for o in p.pieces[n:]: o.matrix_basis = up @ o.matrix_basis
p.tube([(-.6, .6, 7.2), (-.7, -1.2, 7.5), (-.8, -2.7, 7.2), (-.85, -3.05, 6.2)], [.6, .65, .6, .3], color="red", sides=6, steps=2, flat=.5)
p.tube([(1.0, .3, 7.7), (1.15, -1.2, 8.0)], .5, color="blue", sides=7, steps=1)     # lunch
p.box((1.0, 1.1, .9), (1.17, -1.6, 8.05), "yellow", bevel=0); p.box((1.0, .8, 1.8), (1.2, -2.25, 8.4), "yellow", rot=(8, 0, 0), bevel=.2, segments=1); p.box((1.1, .25, 1.95), (1.2, -2.7, 8.45), "darkorange", rot=(8, 0, 0), bevel=0)
p.plate([(-1.5, .9), (1.5, .9), (1.7, -.6), (1.0, -1.6), (-1.0, -1.6), (-1.7, -.6)], .3, (.1, .05, 5.0), "white", rot=(-14, 0, 0), bevel=0)      # bib
p.plate([(.8 * a, .8 * b) for a, b in ((0, -.9), (.95, .1), (.75, .75), (.3, .75), (0, .4), (-.3, .75), (-.75, .75), (-.95, .1))], .3, (.1, -.1, 4.9), "red", rot=(-14, 0, 0), bevel=0, shade=False)
for s in (-1, 1):                                                              # leaf arms
    p.tube([(s * .4, 1.0, 3.6), (s * 1.6, .4, 3.2), (s * 2.5, -.6, 3.7)], [.35, .3, .3], color="green", sides=5, steps=2)
    leaf(p, (s * 2.45, -.35, 3.0), 1.7, "lime", rot=(12, s * 12, 0), depth=.35)
    leaf(p, (s * .8, 1.3, 2.4), 2.7, "darkgreen", rot=(-22, s * 48, s * 8), depth=.35)
p.box((.32, .32, 2.6), (-2.6, -.85, 4.4), "steel", bevel=0); p.box((1.3, .32, .4), (-2.6, -.85, 5.7), "steel", bevel=0)
for x in (-.5, 0, .5): p.box((.28, .3, 1.1), (-2.6 + x, -.85, 6.35), "steel", bevel=0)
p.box((.4, .34, 1.6), (2.6, -.85, 3.9), "wood", bevel=0); p.plate([(-.3, 0), (.3, 0), (.42, 1.6), (.1, 2.4), (-.3, 2.5)], .28, (2.6, -.85, 4.6), "steel", bevel=0)
p.hull("cyl", (5, 2.4), (0, .5, 1.2), color="terracotta"); p.hull("cyl", (1.6, 4), (.2, 1.1, 4.4), color="green"); p.hull("cyl", (5.6, 4.6), (0, -.4, 8.8), color="purple")
p.finish()
