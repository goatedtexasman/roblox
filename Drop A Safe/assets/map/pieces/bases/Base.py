"""The six player bases: one toy castle crossed with a bank vault, in six colour sets."""
import math
import bmesh
from mathutils import Matrix, Vector
from kit import Piece

R = math.radians
OCT = [(1, .5), (.5, 1), (-.5, 1), (-1, .5), (-1, -.5), (-.5, -1), (.5, -1), (1, -.5)]      # section of the roof beams
#          main      dark           floor       carpet   gold trim
SETS = {
    "Red":    ("red",    "darkred",     "ham",      "cream", "gold"),
    "Orange": ("orange", "darkorange",  "skin",     "cream", "gold"),
    "Yellow": ("yellow", "cheeseshade", "lemon",    "white", "amber"),
    "Green":  ("green",  "darkgreen",   "mint",     "cream", "gold"),
    "Blue":   ("blue",   "darkblue",    "sky",      "white", "gold"),
    "Purple": ("purple", "darkpurple",  "lavender", "white", "gold"),
}


def move(objs, at, turn=0):
    """Put pieces built around the origin (front to -Y) somewhere else, turned around Z."""
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(R(turn), 4, "Z")
    for o in objs: o.matrix_basis = m @ o.matrix_basis


def block(p, size, at, color, c=.3, **kw):
    """Box that stands at `at` (middle of its bottom): only the top is bevelled and there is no underside. 18 triangles."""
    x, y, z = size[0] / 2, size[1] / 2, size[2]
    bm = bmesh.new()
    rings = [[bm.verts.new((a * (x - i), b * (y - i), h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
             for i, h in ((0, 0), (0, z - c), (c, z))]
    for r, s in zip(rings, rings[1:]):
        for k in range(4): bm.faces.new((r[k], r[(k + 1) % 4], s[(k + 1) % 4], s[k]))
    bm.faces.new(rings[2])
    me_fix = bm.faces.new(rings[0][::-1])       # closed while normals are worked out ...
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.faces.remove(me_fix)                      # ... then opened again
    return p._mesh(bm, at, (0, 0, 0), (1, 1, 1), color=color, bevel=0, **{"smooth": 0, **kw})


def turned(p, profile, color, sides, smooth=30):
    """Lathe lying on its back: height points to -Y, for round things on a wall."""
    return p.lathe(profile, (0, 0, 0), color, (90, 0, 0), sides, smooth=smooth)


def rivet(p, x, y, z, r=.34, color="lightgrey"):
    """Fat bolt head on a surface that faces -Y."""
    return p.cyl(r, .5, (x, y - .1, z), color, rot=(90, 0, 0), top=r * .6, sides=5, bevel=0, smooth=0)


def vault_door(p, at, turn, r, dark, trim):
    k = r / 3.7
    o = [turned(p, [(r, -.3), (r, .45), (r * .8, .8)], "white", 14),
         turned(p, [(r * .82, -.2), (r * .82, 1.0), (0, 1.1)], "steel", 14),
         turned(p, [(r * .46, .95), (0, 1.5)], dark, 10),
         p.torus(1.6 * k, .3 * k, (0, -1.75, 0), trim, rot=(90, 0, 0), sides=8, ring=4),
         turned(p, [(.6 * k, 1.2), (.6 * k, 2.1), (0, 2.35)], trim, 6)]
    for a in (15, 75, 135):
        o.append(p.box((3.9 * k, .34, .4 * k), (0, -1.75, 0), trim, rot=(0, a, 0), bevel=0))
    for i in range(4):
        a = R(90 * i + 45)
        o.append(rivet(p, r * .6 * math.cos(a), -1.1, r * .6 * math.sin(a), .34 * k, "white"))
    for z in (-1.5 * k, 1.5 * k):
        o.append(p.box((1.7 * k, 1.1, 1.1 * k), (r * .98, -.45, z), "grey", bevel=0))
    move(o, at, turn)


def window(p, at, turn, trim):
    """Dungeon window with fat bars."""
    arch = [(-1.5, -2), (1.5, -2), (1.5, .8), (.9, 1.8), (-.9, 1.8), (-1.5, .8)]
    o = [p.plate([(x * 1.4, z * 1.25) for x, z in arch], .7, (0, -.1, 0), "white", bevel=0),
         p.plate(arch, .3, (0, -.4, 0), "navy", bevel=0, shade=False),
         p.box((5, 1.4, .8), (0, -.3, -2.5), "white", bevel=0)]
    for x in (-.8, 0, .8):
        o.append(p.box((.42, .4, 3.9), (x, -.62, -.2), trim, bevel=0))
    move(o, at, turn)


def dollar(p, x, y, z, s, color):
    pts = [(.85, .75), (.45, 1.15), (-.45, 1.15), (-.85, .7), (-.6, .2), (.6, -.2), (.85, -.7), (.45, -1.15), (-.45, -1.15), (-.85, -.75)]
    p.tube([(x + a * s, y, z + b * s) for a, b in pts], .3 * s, color=color, sides=4, steps=1, shade=False)
    for k in (1, -1): p.box((.42 * s, .4 * s, .6 * s), (x, y, z + k * 1.5 * s), color, bevel=0, shade=False)


def flower(p, x, y, z, h, petal, heart, lean):
    p.tube([(x, y, z), (x + lean, y - .1, z + h)], .22, color="darkgreen", sides=4, steps=1)
    pts = [((1.65 if i % 2 else .95) * math.cos(R(36 * i)), (1.65 if i % 2 else .95) * math.sin(R(36 * i))) for i in range(10)]
    p.plate(pts, .5, (x + lean, y - .2, z + h), petal, rot=(-25, lean * 20, 0), bevel=0)
    p.ball((1.4, 1, 1.4), (x + lean, y - .5, z + h + .1), heart, detail=1)


def base(name):
    main, dark, floor, carpet, trim = SETS[name]
    p = Piece("Base" + name, budget=4500)

    # ---- floor: big calm tiles either side of a carpet
    block(p, (62.6, 46.6, .9), (0, 0, -1), dark, .1, shade=False)
    for s in (-1, 1):
        for a in range(3):
            for b in range(5):
                p.box((7.35, 8.7, .3), (s * (10.6 + a * 7.6), -18 + b * 9, -.15), floor, bevel=0, shade=False)
    block(p, (13.4, 46.9, 1.04), (0, 0, -1), main, .1, shade=False)
    block(p, (11, 47.2, 1.08), (0, 0, -1), carpet, .1, shade=False)

    # ---- walls with a dark foot, a white ledge and battlements
    for s in (-1, 1):
        p.box((1.5, 46, 9.3), (s * 31, 0, 4.4), main, bevel=0)
        block(p, (2.3, 46, 2.3), (s * 31, 0, -.9), dark)
        block(p, (2.5, 44.7, .8), (s * 31, -.65, 8.7), "white", .2)
        for b in (-1, 1):
            for k in range(3): block(p, (2.0, 3.8, 2.0), (s * 31, b * (4.7 + k * 6.75), 9.4), main, .45)
        for k in range(2): block(p, (3.8, 2.0, 2.0), (s * (18.8 + k * 6.75), 23, 9.4), main, .45)
        block(p, (17, 2.5, .8), (s * 22.6, 23, 8.7), "white", .2)
    p.box((62, 1.5, 9.0), (0, 23, 4.25), main, bevel=0)
    block(p, (62, 2.3, 2.3), (0, 23, -.9), dark)

    # ---- inside: quiet panels, and a tiny vault door in the back wall for the mouse
    for s in (-1, 1):
        for y in (-11.5, 11.5): p.box((.5, 17, 4.6), (s * 30.2, y, 5), dark, bevel=0)
        p.box((19.5, .5, 4.6), (s * 17.5, 22.2, 5), dark, bevel=0)
    mouse = [turned(p, [(1.3, -.4), (1.3, .5), (1.0, .7), (0, .7)], "white", 8), turned(p, [(.9, .5), (.9, .95), (0, .95)], trim, 8)]
    for a in (0, 90): mouse.append(p.box((1.1, .3, .28), (0, -1.05, 0), "white", rot=(0, a + 20, 0), bevel=0, shade=False))
    move(mouse, (5.5, 21.9, 1.3))
    p.box((1.8, 1.1, .3), (5.5, 20.7, .08), main, bevel=0, shade=False)
    p.plate([(-.6, 0), (.6, 0), (.6, .75)], .6, (7.5, 21, -.02), "cheese", rot=(0, 0, 20), bevel=0)

    # ---- outside of the walls: vault doors, dungeon windows, rivets
    for s in (-1, 1):
        t = 90 * s
        vault_door(p, (s * 31.75, -11.5, 4.75), t, 3.7, dark, trim)
        window(p, (s * 31.75, 11.5, 5), t, trim)
        for y in (-18.5, 4, 18.5): move([rivet(p, 0, 0, 0, .55)], (s * 31.75, y, 7.2), t)
        window(p, (s * 18, 23.75, 5), 180, trim)
        move([rivet(p, 0, 0, 0, .55)], (s * 9, 23.75, 7.2), 180)
    vault_door(p, (0, 23.75, 4.75), 180, 3.7, dark, trim)

    # ---- posts: round turrets on the corners, stubby ones in the middle of the sides
    for s in (-1, 1):
        for y in (-23, 0, 23):
            at = (s * 31, y, 0)
            p.lathe([(1.55, -.6), (1.55, 18)], at, "white", sides=10, smooth=40)
            p.lathe([(2.3, -.9), (1.5, 2.1)], at, dark, sides=10, smooth=30)
            p.lathe([(1.5, 14.8), (2.15, 15.5), (1.5, 16.2)], at, trim, sides=10, smooth=50)
            if y:
                p.lathe([(1.4, 17.9), (2.7, 18.1), (1.25, 21.2), (0, 24)], at, main, sides=10, smooth=30)
                p.cyl(.2, 4.4, (s * 31, y, 25.2), "white", sides=4, bevel=0)
                p.plate([(0, -1.2), (4.2, 0), (0, 1.2)], .35, (s * 31, y, 26.0), trim, rot=(0, 0, 0 if s > 0 else 180), bevel=0)
            else:
                p.lathe([(1.4, 17.8), (2.5, 18.5), (1.2, 19.2)], at, "white", sides=10, smooth=50)
                p.lathe([(1.0, 18.7), (1.6, 19.9), (1.15, 21.1), (0, 21.7)], at, trim, sides=10, smooth=60)
            p.hull("cyl", (3.2, 18), (s * 31, y, 9), color="white")

    # ---- open roof frame
    for s in (-1, 1): p.plate(OCT, 45, (s * 31, 0, 17.2), main, bevel=0, smooth=0)
    for y in (-23, 0, 23): p.plate(OCT, 61, (0, y, 17.2), main, rot=(0, 0, 90), bevel=0, smooth=0)

    # ---- sign on the back wall with the safe dial above it
    p.box((27, 1.15, 5.8), (0, 23.25, 11.5), "navy", bevel=0)
    for z in (8.55, 14.45): p.box((28.4, 2.0, .9), (0, 23.05, z), trim, bevel=.25, segments=1)
    for s in (-1, 1): p.box((1.0, 1.8, 6.0), (s * 13.55, 23.05, 11.5), trim, bevel=0)
    dial = lambda prof, c, n: p.lathe(prof, (0, 23, 17.6), c, (90, 0, 0), n, smooth=30)
    dial([(2.4, -1.3), (3.0, -1.0), (3.0, 1.0), (2.4, 1.3)], trim, 14)
    dial([(2.45, -1.4), (2.45, 1.4)], "navy", 14)
    dial([(1.15, -1.7), (1.15, 1.7)], "white", 10)
    for i in range(4):
        a = 90 * i
        p.box((.45, 2.9, .7), (1.85 * math.sin(R(a)), 23, 17.6 + 1.85 * math.cos(R(a))), "white", rot=(0, a, 0), bevel=0, shade=False)
    p.box((.45, 3.9, 1.5), (.2, 23, 17.95), "red", rot=(0, 35, 0), bevel=0, shade=False)

    # ---- front beam: crown on top, bunting below (never lower than 12)
    p.plate([(-3.4, 0), (3.4, 0), (4.2, 4), (2.1, 2.2), (0, 5), (-2.1, 2.2), (-4.2, 4)], 1.3, (0, -23, 18), trim, bevel=.2, segments=1)
    p.box((7.8, 1.9, 1.3), (0, -23, 18.5), trim, bevel=0)
    for x, z in ((-4.2, 22.2), (0, 23.3), (4.2, 22.2)): p.ball(1.4, (x, -23, z), "white", detail=1)
    for x, c in ((-2.2, main), (0, "white"), (2.2, main)): p.box((.9, 2.3, .9), (x, -23, 18.5), c, rot=(0, 45, 0), bevel=0)
    flags = [main, "white", trim]; i = 0
    sag = lambda t: 16.3 - 4 * t * (1 - t)
    for k in range(3):
        x0 = -28.8 + k * 19.2
        p.tube([(x0 + 19.2 * t / 4, -23.9, sag(t / 4)) for t in (0, 2, 4)], .17, color="white", sides=4, steps=1)
        for j in range(4):
            t = (j + .5) / 4
            p.plate([(-1.8, .1), (1.8, .1), (0, -2.9)], .3, (x0 + 19.2 * t, -23.9, sag(t)), flags[i % 3], rot=(0, (.5 - t) * -14, 0), bevel=0)
            i += 1

    # ---- "$" banners on the front posts, flower boxes beside the entrance
    for s in (-1, 1):
        x = s * 31
        p.cyl(.3, 6.4, (x, -25.1, 14.9), trim, rot=(0, 90, 0), sides=5, bevel=0)
        p.ball(1.2, (x + s * 3.2, -25.1, 14.9), trim, detail=1)
        p.plate([(-2.5, 9.2), (-2.5, 0), (0, 1.6), (2.5, 0), (2.5, 9.2)], .4, (x, -25.1, 5.7), "white", bevel=0)
        p.plate([(-2.0, 8.6), (-2.0, .9), (0, 2.15), (2.0, .9), (2.0, 8.6)], .3, (x, -25.27, 5.9), main, bevel=0)
        dollar(p, x, -25.5, 11, 1.25, "brown" if name == "Yellow" else "white")
        fx = s * 24
        block(p, (8, 2.6, 2.4), (fx, -25.6, -1), "wood", .1)
        p.box((8.5, 3.1, .7), (fx, -25.6, 1.25), "tan", bevel=0)
        block(p, (7.6, 2.2, .6), (fx, -25.6, 1.4), "darkgreen", .25)
        flower(p, fx - s * 1.9, -25.6, 1.7, 1.7, "hotpink", "yellow", -s * .3)
        flower(p, fx + s * 1.7, -25.5, 1.7, 2.6, "white", "amber", s * .3)
        p.hull("box", (8, 2.6, 2.5), (fx, -25.6, .25), color="wood")

    # ---- faces nobody can see
    p.cull(lambda c, n: n.z < -.9 and c.z < .1)                                                  # on the ground
    p.cull(lambda c, n: abs(n.z) < .1 and -.2 < c.z < -.1 and abs(c.y) < 22)                     # inside the tile grooves
    p.cull(lambda c, n: abs(n.z) > .9 and math.hypot(abs(c.x) - 31, min(abs(c.y), abs(abs(c.y) - 23))) < .1 and c.z < 19.3)   # turret ends
    p.cull(lambda c, n: 16 < c.z < 18.3 and (abs(n.x) > .99 and abs(abs(c.x) - 30.5) < .01 or abs(n.y) > .99 and abs(abs(c.y) - 22.5) < .01))  # beam ends
    p.cull(lambda c, n: n.x * (1 if c.x > 0 else -1) < -.99 and 31 < abs(c.x) < 31.74 and c.z > 1.5 and abs(c.y) < 22)      # backs on the side walls
    p.cull(lambda c, n: n.x * (1 if c.x > 0 else -1) < -.99 and 31 < abs(c.x) < 32.1 and abs(c.y - 11.5) < 1.6 and 2.5 < c.z < 7)
    p.cull(lambda c, n: n.y < -.99 and 23.01 < c.y < 23.74 and c.z < 8.4)                        # backs on the back wall
    p.cull(lambda c, n: abs(n.x) > .99 and math.hypot(c.y + 11.5, c.z - 4.75) < .02 and abs(c.x) < 33.8)   # hidden discs of the vault doors
    p.cull(lambda c, n: abs(n.y) > .99 and math.hypot(c.x, c.z - 4.75) < .02 and 23 < c.y < 25.8)
    p.cull(lambda c, n: abs(n.y) > .99 and math.hypot(c.x, c.z - 17.6) < .02 and abs(abs(c.y - 23) - 1.3) < .02)   # behind the dial
    p.finish()


for name in SETS: base(name)
