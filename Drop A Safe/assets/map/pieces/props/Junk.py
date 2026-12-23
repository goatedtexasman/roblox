"""Crates, barrels, a piano that has been dropped before, and a skip with a lodger."""
import math
from mathutils import Matrix, Vector
from kit import Piece

R = math.radians
SIDE = (0, 0, 90)      # turns a plate so its outline reads (y, z)


def crate(p, s, at, turn, tilt, wood, frame, braces):
    """Dark box in a fat frame. Returns put(): add a box in the crate's own tilted space."""
    M = Matrix.Rotation(R(turn), 4, "Z") @ Matrix.Rotation(R(tilt), 4, "Y")

    def put(make, size, q, c, lean=0, **kw):
        r = [math.degrees(a) for a in (M @ Matrix.Rotation(R(lean), 4, "Y")).to_euler()]
        return make(size, at=Vector(at) + M @ Vector(q), color=c, rot=r, **{"bevel": 0, **kw})
    b, w = .62, s - .5
    put(p.box, (w, w, w), (0, 0, 0), wood)
    for z in (-1, 1): put(p.box, (s, s, b), (0, 0, z * (s - b) / 2), frame, bevel=.16, segments=1)
    for x in (-1, 1):
        for y in (-1, 1): put(p.box, (b, b, s - b), (x * (s - b - .1) / 2, y * (s - b - .1) / 2, 0), frame)
    for y in braces: put(p.box, ((s - 1) * 1.24, .34, .55), (0, y * (s / 2 - .27), 0), frame, lean=40 * y)
    return put, w / 2


# ---- crates: somebody lives in one, and the top one stands on its head
p = Piece("Crates", budget=700)
crate(p, 4.1, (-1.75, .1, 2.05), 5, 0, "tan", "wood", (-1, 1))
put, f = crate(p, 3.7, (2.0, -.2, 1.85), -7, 0, "bread", "crust", (1,))
disc = lambda r: lambda _, **k: p.plate([(r * math.cos(R(a)), r * math.sin(R(a))) for a in range(0, 360, 36)], .2, **k)
put(p.box, (2.5, .2, 1.15), (0, -f, .1), "black", shade=False)
for x in (-.6, .6):
    put(disc(.47), None, (x, -f - .1, .1), "white", shade=False)
    put(disc(.24), None, (x - .1, -f - .17, .26), "black", shade=False)
put, f = crate(p, 3.6, (-.15, 0, 6.06), 13, 3.5, "tan", "wood", (1,))
put(lambda o, **k: p.plate(o, .22, **k), [(-.42, 1.0), (.42, 1.0), (.42, -.1), (.95, -.1), (0, -1.05), (-.95, -.1), (-.42, -.1)], (0, -f, 0), "red", shade=False)
p.cull(lambda c, n: n.z < -.9 and c.z < .1)
p.hull("box", (4.1, 4.1, 4.1), (-1.75, .1, 2.05), color="wood", turn=5)
p.hull("box", (3.7, 3.7, 3.7), (2.0, -.2, 1.85), color="crust", turn=-7)
p.hull("box", (3.6, 3.6, 3.8), (-.15, 0, 6.0), color="wood", turn=13)
p.finish()

# ---- barrels: something in the top one is waving
p = Piece("Barrels", budget=800)


def barrel(p, at, body, band, rot=(0, 0, 0)):
    p.lathe([(1.32, 0), (1.56, 1), (1.56, 2.3), (1.32, 3.3)], at, body, rot=rot, sides=10, smooth=50)
    for z in (1, 2.3): p.lathe([(1.44, z - .32), (1.68, z), (1.44, z + .32)], at, band, rot=rot, sides=10, smooth=60)


for x, y in ((-1.82, 1.35), (1.82, 1.35), (0, -1.38)): barrel(p, (x, y, 0), "orange", "charcoal")
barrel(p, (-.2, .15, 3.22), "blue", "charcoal", rot=(0, 4, 0))
p.plate([(-.95, -.7), (.95, -.7), (0, 1.0)], .5, (0, -2.8, 1.6), "yellow", bevel=0, shade=False)
p.box((.26, .3, .7), (0, -2.94, 1.72), "black", bevel=0, shade=False); p.box((.26, .3, .24), (0, -2.94, 1.12), "black", bevel=0, shade=False)
p.lathe([(1.58, -.3), (1.6, .08), (.95, .34), (0, .42)], (.03, .15, 6.45), "slime", glow=True, sides=10, smooth=80)
for a, L in ((-100, 2.3), (-20, 1.3), (120, 1.9)):
    x, y = .05 + 1.36 * math.cos(R(a)), .15 + 1.36 * math.sin(R(a))
    p.lathe([(0, -L), (.42, -L + .35), (.34, -L * .5), (.45, .1)], (x, y, 6.42), "slime", glow=True, sides=5, smooth=80)
p.box((.7, .6, .9), (.05, .15, 6.9), "white", bevel=0)                                      # a gloved hand
p.box((1.4, .75, .75), (.05, .15, 7.35), "white", taper=1.15, bevel=0)
for x, a, l in ((-.5, -14, .85), (.05, 0, .9), (.6, 14, .85)): p.box((.42, .55, l), (x, .15, 7.93), "white", rot=(0, a, 0), bevel=0)
p.box((.9, .55, .4), (-.9, .15, 7.3), "white", rot=(0, 30, 0), bevel=0)
p.cull(lambda c, n: abs(n.z) > .9 and (c.z < .1 or any(abs(c.z - z) < .1 for z in (.68, 1.32, 1.98, 2.62, 3.9, 4.54, 5.2, 5.84))))
p.cull(lambda c, n: (6.38 < c.z < 6.57 and n.z > .95) or (6 < c.z < 6.3 and n.z < -.95))   # under the slime
p.cull(lambda c, n: (3.1 < c.z < 3.35 and n.z < -.9) or (7.3 < c.z < 7.4 and n.z > .9) or (c.y < -2.4 and n.y > .99 and abs(c.x) < .1))
p.hull("box", (6.8, 5.7, 3.3), (0, 0, 1.65), color="orange"); p.hull("cyl", (3.2, 3.5), (-.05, .15, 5.0), color="blue")
p.finish()

# ---- piano: it has been dropped before. Rope still on it, one leg is a pile of books, plasters on
p = Piece("PropPiano", budget=1100)
p.box((7.9, 2.2, 4.9), (0, 1.4, 2.65), "terracotta", bevel=.14, segments=1)
p.box((8.4, 2.7, .45), (0, 1.27, 5.05), "brown", bevel=.14, segments=1)
p.box((8.2, 2.6, .4), (0, 1.3, .22), "brown", bevel=.1, segments=1)
p.box((8.0, 1.7, .5), (0, -.3, 2.3), "brown", bevel=.12, segments=1)
for s in (-1, 1): p.box((.6, 1.6, 1.05), (s * 3.75, -.25, 2.85), "brown", bevel=.14, segments=1)
p.box((6.9, .2, 1.5), (0, .3, 4.0), "crust", bevel=0)
for k in range(10):
    a, dz = {3: (-24, .22), 7: (0, -.0)}.get(k, (0, 0))
    if k == 7: continue                                                                      # a missing tooth
    p.box((.6, 1.15, .32), (-3.0 + k * .667, -.45, 2.66 + dz), "white", rot=(a, 0, 0), bevel=0, shade=False)
for k in (0, 1, 4, 5, 8): p.box((.34, .7, .3), (-2.67 + k * .667, -.15, 2.88), "black", bevel=0, shade=False)
p.box((.55, .55, 2.1), (3.55, -.75, 1.05), "brown", taper=1.25, bevel=0)
for k, (c, a) in enumerate((("teal", 6), ("yellow", -12), ("blue", 4), ("red", -5))):         # the other leg: books
    p.box((1.35, 1.1, .54), (-3.35, -.7, .27 + k * .52), c, rot=(0, 0, a), bevel=0)
for a, y in ((38, .2), (-42, .12)): p.box((2.3, .24, .7), (-2.0, y, 4.0), "skin", rot=(0, a, 0), bevel=.09, segments=1)
p.box((.62, .3, .62), (-2.0, .08, 4.0), "cream", rot=(0, -4, 0), bevel=0)
p.box((1.5, .16, 1.25), (2.55, .16, 3.95), "cream", rot=(0, 9, 0), bevel=0, shade=False)          # sheet music
for k in range(3): p.box((1.1, .16, .12), (2.6 - k * .05, .11, 4.3 - k * .34), "black", rot=(0, 9, 0), bevel=0, shade=False)
rope = [(.4, -.12, 5.15), (.4, 1.3, 5.3), (.4, 2.6, 5.15), (.4, 2.6, 2.7), (.4, 2.6, .3)]
p.tube(rope, .2, color="tan", sides=6, steps=1)
p.tube([(.4, -.1, 5.2), (.45, .02, 4.2), (.4, -.02, 3.2)], .2, color="tan", sides=6, steps=1)
p.ball(.72, (.4, -.12, 4.95), "bread", detail=1)
p.tube([(.4, -.2, 4.95), (1.0, -.35, 4.7), (1.25, -.38, 4.0), (1.15, -.4, 3.75)], [.2, .2, .2, .34], color="tan", sides=6, steps=2)
p.cyl(.85, .5, (.3, -1.9, 1.85), "red", sides=12, bevel=.14, segments=1)
p.cyl(.22, 1.3, (.3, -1.9, 1.0), "brown", sides=6, bevel=0)
p.lathe([(.8, 0), (.7, .25), (.2, .5)], (.3, -1.9, 0), "brown", sides=8, smooth=30)
p.cull(lambda c, n: n.z < -.9 and c.z < .1)
p.hull("box", (8.2, 2.8, 5.3), (0, 1.35, 2.65), color="terracotta"); p.hull("box", (8, 1.2, 2.9), (0, -.6, 1.45), color="brown")
p.hull("cyl", (1.7, 2.1), (.3, -1.9, 1.05), color="red")
p.finish()

# ---- skip: overfull, and the cat on top is not moving for anybody
p = Piece("Skip", budget=1200)
p.plate([(-5.15, 3.5), (5.15, 3.5), (3.9, .25), (-3.9, .25)], 5.3, (0, 0, 0), "yellow", bevel=.2, segments=1)
for s in (-1, 1):
    p.box((10.6, .5, .6), (0, s * 2.75, 3.45), "amber", bevel=.15, segments=1)
    p.box((.5, 5.4, .58), (s * 5.05, 0, 3.45), "amber", bevel=0)
    p.box((7.4, 5.0, .4), (0, 0, .2), "charcoal", bevel=0) if s > 0 else None
    for x, a in ((-2.6, 8), (0, 0), (2.6, -8)): p.box((.55, .4, 2.9), (x, s * 2.7, 1.8), "amber", rot=(0, -a, 0), bevel=0)
    for x in (-3.9, -1.3, 1.3, 3.5):
        p.plate([(-.75, -.45), (-.05, -.45), (.6, .45), (-.1, .45)], .1, (x, s * 2.68, 2.55), "black", bevel=0, shade=False)
    p.cyl(.42, .7, (s * 4.75, 0, 2.0), "charcoal", rot=(0, 90, 0), sides=8, bevel=0)
p.lathe([(4.7, 0), (4.0, .9), (2.2, 1.5), (0, 1.6)], (0, 0, 0), "storm", sides=10, smooth=0)
heap = p.pieces[-1]; heap.data.transform(Matrix.Diagonal((1, .54, 1, 1))); heap.location = (0, 0, 3.4)
for x, y, s, c in ((-3.7, -.9, 1.35, "charcoal"), (3.5, 1.1, 1.45, "darkgrey")):   # bin bags
    p.lathe([(s * .7, 0), (s, .5 * s), (s * .75, 1.15 * s), (s * .16, 1.45 * s), (s * .4, 1.85 * s)], (x, y, 3.7), c, sides=8, smooth=70)
p.torus(.95, .38, (3.55, -1.5, 4.55), "black", rot=(68, 0, 28), sides=10, ring=4)              # tyre
p.box((1.7, 1.3, 1.5), (-4.0, .9, 5.2), "teal", rot=(8, -14, 25), bevel=.18, segments=1)
p.box((5.0, 3.4, .75), (.1, -.35, 5.25), "white", rot=(6, 3, -5), bevel=.26, segments=1)        # mattress
for x in (-1.5, 1.6): p.box((.6, 2.95, .2), (x + .1, -.4 + x * -.09, 5.57 - x * .05), "sky", rot=(6, 3, -5), bevel=0)
p.tube([(1.9, 1.7, 4.6), (2.4, 1.9, 7.2)], .2, color="wood", sides=6, steps=1)                 # plunger, still good
p.lathe([(.85, 0), (.75, .5), (.3, .8), (.2, .8)], (2.35, 1.88, 7.0), "red", rot=(-4, 10, 0), sides=9, smooth=50)
# cat
p.ball((3.3, 2.3, 1.7), (.35, -.3, 6.15), "orange", detail=2)
p.ball((1.6, 1.35, 1.3), (-1.0, -.95, 6.2), "orange", detail=2)
for s in (-1, 1):
    p.cyl(.36, .7, (-1.0 + s * .48, -.85, 6.9), "darkorange", rot=(0, s * 16, 0), top=0, sides=4, bevel=0, smooth=0)
    p.tube([(-1.0 + s * .38 - .24, -1.56, 6.3), (-1.0 + s * .38 - .11, -1.6, 6.19), (-1.0 + s * .38 + .11, -1.6, 6.19), (-1.0 + s * .38 + .24, -1.56, 6.3)], .08, color="black", sides=4, steps=1, shade=False)
p.ball((.7, .5, .45), (-1.0, -1.55, 5.95), "cream", detail=1)
p.tube([(1.8, .1, 6.1), (1.95, -1.1, 5.9), (.9, -1.65, 5.85), (-.2, -1.6, 5.8)], [.34, .34, .32, .26], color="darkorange", sides=6, steps=2)
for x in (0, .7, 1.4): p.box((.34, 1.5, .3), (x, -.2, 6.93 - abs(x - .35) * .12), "darkorange", rot=(0, (x - .35) * 18, 0), bevel=0)
p.cull(lambda c, n: n.z < -.9 and (c.z < .1 or 3.1 < c.z < 4))
p.cull(lambda c, n: 2.5 < c.z < 2.6 and abs(n.x) < .1 and abs(c.x) < 4.7 and n.y * c.y < 0)
p.hull("box", (10.4, 5.8, 3.7), (0, 0, 1.85), color="yellow"); p.hull("box", (8.4, 4.4, 1.9), (0, 0, 4.6), color="storm")
p.hull("box", (3.6, 2.4, 1.5), (0, -.4, 6.2), color="orange")
p.finish()
