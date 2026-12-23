"""Rusty: the free starter safe. Dragged out of a junkyard, patched up, still lovable."""
import math
import bmesh, bpy
from mathutils import Euler, Matrix, Vector
from kit import Safe

i = Safe("Rusty")
H, R, MID = (2.45, 2.15, 2.05), 0.5, -0.2      # half size, corner radius, height of the body's middle
DENTS = [  # where, how wide, push
    ((2.8, -1.7, 1.9), 1.6, (-0.45, 0.1, -0.6)),
    ((-2.7, 1.7, -1.6), 1.3, (0.6, -0.2, 0.1)),
    ((2.7, 0.1, 0.0), 1.6, (-0.6, 0, 0)),
    ((-1.3, 2.3, 1.0), 1.3, (0, -0.6, 0)),
    ((0.9, 0.7, 2.0), 1.4, (0, 0, -0.35)),
    ((-2.5, 2.2, 1.8), 1.0, (0.3, -0.3, -0.3)),
]


def warp(p):
    """Point on the -1..1 cube -> point on the bulging, leaning, dented body."""
    q = Vector(a * h for a, h in zip(p, H))
    core = Vector(max(-(h - R), min(h - R, a)) for a, h in zip(q, H))
    q = core + (q - core).normalized() * R
    x, y, z = q; t = z / H[2]
    x = x * (1.02 + 0.1 * (1 - t * t) - 0.05 * t) + 0.16 * t
    if y > 0: y *= 1 + 0.08 * (1 - t * t)
    if z > 0: z -= 0.1 * x * t
    q = Vector((x, y, z + MID))
    for at, r, push in DENTS:
        f = max(0, 1 - (q - Vector(at)).length / r)
        q = q + Vector(push) * (f * f * (3 - 2 * f))
    return q


SIDES = {"left": lambda u, v: (-1, -u, v), "right": lambda u, v: (1, u, v), "front": lambda u, v: (u, -1, v),
         "back": lambda u, v: (-u, 1, v), "top": lambda u, v: (u, v, 1), "under": lambda u, v: (u, -v, -1)}


def on(side, u, v, lift=0.0):
    """Spot on the body's skin, lifted straight off it. u goes right and v up as you look at that side."""
    f, e = SIDES[side], 0.03
    n = (warp(f(u + e, v)) - warp(f(u - e, v))).cross(warp(f(u, v + e)) - warp(f(u, v - e))).normalized()
    return warp(f(u, v)) + n * lift


def register(bm, color, **kw):
    return i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, **kw)


def skin(side, u, v, ring, color, lift=0.07):
    """A patch that follows the dents. ring: outline as (du, dv)."""
    bm = bmesh.new(); mid = bm.verts.new(on(side, u, v, lift)); rows = []
    for k, l in ((0.45, lift), (0.93, lift), (1, -0.1)):
        rows.append([bm.verts.new(on(side, u + a * k, v + b * k, l)) for a, b in ring])
    n = len(ring)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((mid, rows[0][k], rows[0][j]))
        for a, b in zip(rows, rows[1:]): bm.faces.new((a[k], b[k], b[j], a[j]))
    return register(bm, color)


def blob(w, h, wobble):
    n = len(wobble)
    return [(w * r * math.cos(2 * math.pi * k / n), h * r * math.sin(2 * math.pi * k / n)) for k, r in enumerate(wobble)]


def quad(w, h, turn=0.0):
    pts = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]
    c, s = math.cos(turn), math.sin(turn)
    return [(w * (a * c - b * s), h * (a * s + b * c)) for a, b in pts]


def patch(side, u, v, w, h, turn, color, rivet):
    ring = quad(w, h, turn)
    skin(side, u, v, ring, color, lift=0.13)
    for k in (0, 2, 4, 6):
        a, b = ring[k]
        i.ball(0.3, on(side, u + a * 0.78, v + b * 0.78, 0.13), rivet, detail=1)


# ---- body
G = [-1, -.78, -.4, 0, .4, .78, 1]
bm = bmesh.new()
for f in SIDES.values():
    g = [[bm.verts.new(warp(f(u, v))) for v in G] for u in G]
    for a in range(6):
        for b in range(6): bm.faces.new((g[a][b], g[a + 1][b], g[a + 1][b + 1], g[a][b + 1]))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
register(bm, "crust", smooth=45)

# rust blotches and what is left of the paint
A, B = (1, .8, 1.1, .85, 1, .78, 1.05, .9, 1.1), (.9, 1.1, .8, 1, 1.1, .85, 1.05, .8, 1)
skin("left", -0.16, 0.66, blob(.3, .2, A), "teal")
skin("left", 0.2, -0.62, blob(.3, .22, B), "darkorange")
skin("right", 0.24, -0.55, blob(.3, .28, A), "darkorange")
skin("right", -0.16, 0.5, blob(.34, .27, B), "teal", lift=0.13)
skin("back", -0.42, 0.42, blob(.36, .3, A), "darkorange")
skin("top", 0.5, 0.1, blob(.28, .34, B), "darkorange", lift=0.13)

# riveted iron bands that got dented together with the body
LOOP = [(u, -1) for u in G[:-1]] + [(1, v) for v in G[:-1]] + [(u, 1) for u in G[:0:-1]] + [(-1, v) for v in G[:0:-1]]


def hoop(y, w, color):
    bm = bmesh.new(); rows = []
    for dy, l in ((-w, -0.15), (-w * 0.85, 0.12), (w * 0.85, 0.12), (w, -0.15)):
        row = []
        for k, (x, z) in enumerate(LOOP):
            (x0, z0), (x1, z1) = LOOP[k - 1], LOOP[(k + 1) % len(LOOP)]
            along = warp((x1, y, z1)) - warp((x0, y, z0))
            across = warp((x, y + 0.05, z)) - warp((x, y - 0.05, z))
            row.append(bm.verts.new(warp((x, y + dy, z)) + across.cross(along).normalized() * l))
        rows.append(row)
    n = len(LOOP)
    for a, b in zip(rows, rows[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    register(bm, color)


for y in (-0.66, 0.68):
    hoop(y, 0.13, "darkbrown")
    for s, at in (("left", -y), ("right", y)):
        for v in (-0.5, 0.5): i.ball(0.3, on(s, at, v, 0.12), "grey", detail=1)
    for u in (-0.6, 0.6) if y < 0 else (): i.ball(0.3, on("top", u, y, 0.12), "grey", detail=1)

# riveted patches
patch("left", 0.02, 0.03, .36, .32, 0.16, "steel", "charcoal")
patch("back", 0.12, -0.3, .4, .34, -0.14, "steel", "charcoal")

# ---- feet: three stubs and a brick
for x, y in ((1.65, -1.4), (1.65, 1.45), (-1.65, 1.45)):
    i.cyl(0.5, 0.75, (x, y, -2.425), "darkbrown", top=0.62, sides=10, bevel=0)
i.box((1.5, 1.05, 0.68), (-1.6, -1.45, -2.46), "darkred", rot=(0, 0, 14), bevel=0.08, segments=1)

# ---- door: hangs from its left side, a bit open and a bit crooked
i.box((3.65, 1.0, 3.15), (-0.08, -1.8, -0.27), "black", bevel=0)
HANG = Matrix.Translation((-1.75, -2.4, -0.15)) @ Euler((0, math.radians(5), math.radians(-7))).to_matrix().to_4x4()


def door(o):                                   # x 0..3.5 from the hinge, z from the middle, front at y = -0.2
    o.matrix_basis = HANG @ o.matrix_basis
    return o


door(i.box((3.5, 0.4, 3.05), (1.75, 0, 0), "darkorange", bevel=0.13, segments=1))
door(i.box((2.85, 0.3, 2.4), (1.75, -0.13, 0), "terracotta", bevel=0.1, segments=1))
for z in (-0.95, 0.95):
    door(i.cyl(0.24, 0.8, (-0.08, -0.12, z), "darkbrown", sides=8, bevel=0.05, segments=1))
    door(i.box((0.95, 0.22, 0.42), (0.42, -0.24, z), "darkbrown", bevel=0))
door(i.plate([(-.55, .4), (.5, .42), (.42, .05), (.12, .12), (-.02, -.25), (-.25, -.05), (-.5, -.3)], 0.2,
             (2.5, -0.24, 0.72), "teal", bevel=0))

# bent dial
door(i.cyl(0.82, 0.25, (1.45, -0.3, 0.12), "darkbrown", rot=(90, 0, 0), sides=16, bevel=0))
door(i.cyl(0.68, 0.3, (1.45, -0.5, 0.12), "cream", rot=(76, 0, 14), sides=14, bevel=0.06, segments=1))
for k in range(6):
    a = math.radians(60 * k + 10)
    spin = Matrix.Translation((1.45, -0.5, 0.12)) @ Euler((math.radians(76), 0, math.radians(14))).to_matrix().to_4x4()
    o = i.box((0.18, 0.12, 0.1), (0.52 * math.cos(a), 0.52 * math.sin(a), 0.16), "charcoal", rot=(0, 0, math.degrees(a)), bevel=0)
    o.matrix_basis = HANG @ spin @ o.matrix_basis
o = i.cyl(0.3, 0.4, (0, 0, 0.3), "red", top=0.24, sides=8, bevel=0.05, segments=1)
o.matrix_basis = HANG @ spin @ o.matrix_basis

# pull handle
door(i.tube([(2.62, -0.2, 0.2), (2.6, -0.72, 0.1), (2.68, -0.75, -0.5), (2.72, -0.2, -0.75)], 0.17, color="charcoal", sides=7, steps=2))

# comedy padlock on the free edge
i.box((0.8, 1.0, 0.4), (2.0, -2.45, -0.55), "darkgrey", bevel=0)
i.torus(0.36, 0.1, (2.05, -2.95, -0.8), "lightgrey", rot=(90, 0, 0), sides=12, ring=5)
i.box((1.05, 0.5, 0.9), (2.05, -2.98, -1.4), "amber", rot=(0, 8, 0), bevel=0.14, segments=1)
i.ball((0.28, 0.2, 0.28), (2.05, -3.22, -1.33), "black", detail=1)
i.box((0.14, 0.12, 0.34), (2.03, -3.22, -1.52), "black", bevel=0)

# ---- top: a bent stovepipe with a weed living in it
i.cyl(0.72, 0.3, (-1.1, 0.4, 2.0), "darkbrown", top=0.62, sides=12, bevel=0)
i.tube([(-1.1, 0.4, 1.8), (-1.15, 0.4, 2.5), (-0.9, 0.4, 2.9), (-0.3, 0.35, 2.95)], 0.42, color="darkorange", sides=10, steps=2)
i.cyl(0.52, 0.26, (-0.3, 0.35, 2.95), "darkbrown", rot=(0, 90, 0), sides=12, bevel=0)
i.cyl(0.36, 0.3, (-0.3, 0.35, 2.95), "black", rot=(0, 90, 0), sides=8, bevel=0)
i.tube([(-0.3, 0.35, 2.9), (0.1, 0.35, 2.88), (0.38, 0.33, 3.2)], 0.08, color="green", sides=4, steps=2)
for dx, turn in ((0.02, 40), (0.2, -35)):
    i.ball((0.5, 0.26, 0.12), (dx + 0.12, 0.35 + math.copysign(0.2, turn), 2.98), "lime", rot=(0, -25, turn), detail=1)
for k in range(5):
    a = math.radians(72 * k + 18)
    i.ball((0.25, 0.14, 0.25), (0.4 + 0.18 * math.cos(a), 0.27, 3.27 + 0.18 * math.sin(a)), "white", detail=1)
i.ball((0.24, 0.24, 0.24), (0.4, 0.25, 3.27), "yellow", detail=1)
for o in i.pieces: o.matrix_basis = Matrix.Translation((0, 0.22, 0)) @ o.matrix_basis   # make room for the door
i.finish()
