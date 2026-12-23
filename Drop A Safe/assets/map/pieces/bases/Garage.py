"""GRANDPA'S GARAGE: the base anyone may rob, and the junk lying around it."""
import math, random
import bmesh
from mathutils import Matrix, Vector
from kit import Piece

R = math.radians


def group(p, start, at, turn=0, tilt=(0, 0)):
    """Move every shape added since index `start`: turn around Z, then to `at`."""
    m = Matrix.Translation(at) @ Matrix.Rotation(R(turn), 4, "Z") @ Matrix.Rotation(R(tilt[0]), 4, "X") @ Matrix.Rotation(R(tilt[1]), 4, "Y")
    for o in p.pieces[start:]: o.matrix_basis = m @ o.matrix_basis


def blob(rx, ry, seed, n=10, wild=.22):
    """Wobbly puddle outline."""
    q = random.Random(seed)
    return [(rx * k * math.cos(2 * math.pi * i / n), ry * k * math.sin(2 * math.pi * i / n))
            for i in range(n) for k in [1 + q.uniform(-wild, wild)]]


def eyes(p, x, y, z, size, look=(0, 0), mid=0):
    """Same look as the kit's eyes for a third of the triangles: domes without a back."""
    for s in (-1, 1):
        p.lathe([(size * .5, 0), (size * .4, size * .2), (0, size * .3)], (mid + s * x, y, z), "white", rot=(90, 0, 0), sides=10, smooth=80, shade=False)
        p.lathe([(size * .28, 0), (size * .2, size * .14), (0, size * .17)], (mid + s * x + look[0] * size * .18, y - size * .2, z + look[1] * size * .2), "black", rot=(90, 0, 0), sides=8, smooth=80, shade=False)


def tray(p, section, color, **kw):
    """Open strip through rows of points: [[row], [row], ...], for shapes whose hidden faces are left out."""
    bm = bmesh.new(); rows = [[bm.verts.new(v) for v in row] for row in section]
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a) - 1): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, **{"smooth": 0, **kw})


# ============================================================ the garage
p = Piece("Garage", budget=6000)
rnd = random.Random(7)
EAVE, TOP = 17.4, 29.5
SLOPE = math.degrees(math.atan2(TOP - EAVE, 33))


def roof(x, y):
    """Height of the roof surface. The ridge sags in the middle, the eaves hardly."""
    s = math.cos(min(abs(y) / 25, 1) * math.pi / 2) ** 2
    ridge, eave = TOP - 3.4 * s, EAVE - .3 * s
    return ridge + (eave - ridge) * abs(x) / 33


# ---- floor: cracked concrete, one hole mended with plywood
p.box((61.8, 45.8, .7), (0, 0, -.6), "grey", bevel=0)
tones = ["lightgrey", "moonshade", "lightgrey", "steel", "moonshade", "lightgrey", "steel", "lightgrey", "lightgrey", "steel", "tan", "moonshade"]
for k in range(12):
    p.box((15.2, 15.03, .4), (-23.25 + (k % 4) * 15.5, -15.33 + (k // 4) * 15.33, -.2), tones[k], bevel=0, shade=False)
for x, y, rx, ry, s in ((16, -13.5, 3.6, 2.7, 1), (-9.5, -8, 2.7, 3.3, 2), (6, 6, 2.6, 2, 5)):      # oil
    p.plate(blob(rx, ry, s), .1, (x, y, .01), "charcoal", rot=(-90, 0, 0), bevel=0, shade=False)
    p.plate(blob(rx * .55, ry * .5, s + 9, 8), .1, (x - .3, y + .3, .05), "indigo", rot=(-90, 0, 0), bevel=0, shade=False)
for x, y, a in ((-24, -4, 20), (24, 2.5, 200), (-15, 17, 75)):                                        # cracks
    p.plate([(-4, .1), (-2, .9), (-.4, -.3), (1.5, .7), (4, -.2), (1.6, .1), (-.5, -.95), (-2, .2)], .08, (x, y, .01), "darkgrey", rot=(-90, 0, a), bevel=0, shade=False)

# ---- side walls: planks of any width and colour
WOODS = ["wood", "bread", "potato", "crust", "tan", "wood", "bread", "skinshade", "potatoshade"]


def widths(total, lo, hi):
    out = []
    while sum(out) < total - lo: out.append(rnd.uniform(lo, hi))
    k = total / sum(out)
    return [w * k for w in out]


def woods(n, odd):
    out = []
    for i in range(n):
        out.append(odd.get(i) or rnd.choice([c for c in WOODS if not out or c != out[-1]]))
    return out


def plank(a, b, thick, z0, top, color, put):
    """Upright plank with chamfered edges and no ends (they are always buried). top(a) = height."""
    c, t = .2, thick / 2
    a, b = a - .06, b + .06          # planks bite into each other, so no light gets through
    ring = [(a, -t + c), (a + c, -t), (b - c, -t), (b, -t + c), (b, t - c), (b - c, t), (a + c, t), (a, t - c), (a, -t + c)]
    bm = bmesh.new(); lo = [bm.verts.new((*put(u, v), z0)) for u, v in ring[:-1]]; hi = [bm.verts.new((*put(u, v), top(u))) for u, v in ring[:-1]]
    for i in range(8):
        if i == 3 and b < 31.4 or i == 7 and a > -31.4: continue        # hidden against the next plank
        bm.faces.new((lo[i], lo[(i + 1) % 8], hi[(i + 1) % 8], hi[i]))
    o = p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, smooth=0)
    mid = sum((v.co for v in o.data.vertices), Vector()) / 16          # open shapes may come out inside out
    for f in o.data.polygons:
        if f.normal.dot(f.center - mid) < 0: f.flip()
    o.data.update()


for side, odd in ((-1, {3: "teal", 7: "mint"}), (1, {2: "sky", 6: "coral"})):
    y, ws = -22.7, widths(45.6, 3.2, 6.6)
    for w, c in zip(ws, woods(len(ws), odd)):
        plank(y, y + w, 1.5 + rnd.uniform(-.2, .15), -1, lambda v: 17.05, c, lambda a, b: (side * 31 + b, a))
        y += w

# ---- back wall, up to the roof, and the gable over the door


def gable(y, thick, z0, ws, colors):
    x = -31.6
    for w, c in zip(ws, colors):
        # the plank under the ridge is split so that both halves follow the roof
        for a, b in (((x, 0), (0, x + w)) if x < -.5 and x + w > .5 else ((x, x + w),)):
            plank(a, b, thick, z0, lambda v: roof(v, y) - .62, c, lambda u, v: (u, y + v))
        x += w


ws = widths(63.2, 4, 7); gable(23.4, 1.05, -1, ws, woods(len(ws), {2: "mint", 9: "sky"}))
ws = widths(63.2, 3.6, 6.6); gable(-23.45, .9, 16.2, ws, woods(len(ws), {3: "teal", 10: "coral"}))
for k, c in enumerate(("bread", "crust", "wood", "potato")):                                          # low boards inside
    p.box((60.6, .8 + k % 2 * .24, 2.2), (0, 22.68, 1.08 + k * 2.18), c, bevel=0)
for z, w in ((8.5, 28.2), (14.5, 28.2)): p.box((w, 1, 1), (0, 22.6, z), "yellow", rot=(0, .6 if z < 10 else -.5, 0), bevel=.18, segments=1)
for s in (-1, 1): p.box((1, 1.1, 7), (s * 13.55, 22.6, 11.5), "yellow", bevel=.18, segments=1)
p.box((26.6, .4, 5.4), (0, 22.95, 11.5), "darkbrown", bevel=0, shade=False)

# ---- roof: fat boards, laid by someone who had to go for lunch
N, STEP = 8, 33 / 8
REDS = ["red", "coral", "terracotta", "red", "darkred", "terracotta", "coral"]
HOLE = (-14.5, -5)


def board(side, k, y0, y1, color, ends):
    xa, xb = max(k * STEP - .5, 0), (k + 1) * STEP + .4
    rows = []
    for y in (y0, y1):
        a, b = roof(xa, y) - .55, roof(xb, y) + .2
        rows.append([(side * x, y, z) for x, z in ((xa, a), (xb - .35, b), (xb, b - .35), (xb, b - .8), (xa, a - .7))])
    o = tray(p, [row[:4] for row in rows], color)
    if o.data.polygons[0].normal.z < 0: o.data.flip_normals()
    # pale underside, so that the inside stays bright
    o = tray(p, [row[3:] for row in rows], "tan" if (k + len(p.pieces)) % 2 else "skin", shade=False)
    if o.data.polygons[0].normal.z > 0: o.data.flip_normals()
    for row, on in zip(rows, ends):
        if on:
            bm = bmesh.new(); bm.faces.new([bm.verts.new(v) for v in row]); e = p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, smooth=0)
            if e.data.polygons[0].normal.y * (1 if row is rows[1] else -1) < 0: e.data.flip_normals()


last = ""
for side in (-1, 1):
    for k in range(N):
        hole = side < 0 and k in (3, 4)
        a, b = rnd.uniform(-10, -4), rnd.uniform(4, 11)
        cuts = [-24.6 + rnd.uniform(-.1, .3), a, b, 25 + rnd.uniform(-.5, .2)]
        spans = list(zip(cuts, cuts[1:]))
        if hole: spans = [(cuts[0], HOLE[0] + (k - 3) * .9), (HOLE[1] - (k - 3) * 1.3, b), (b, cuts[3])]
        for j, (y0, y1) in enumerate(spans):
            c = rnd.choice([c for c in REDS if c != last]); last = c
            if (side, k, j) in ((-1, 6, 1), (1, 2, 0)): c = "teal"
            if (side, k, j) in ((-1, 1, 2), (1, 5, 1)): c = "amber"
            board(side, k, y0, y1, c, (j == 0 or hole and j == 1, j == len(spans) - 1 or hole and j == 0))


def onroof(side, x, y, lift, spin=0):
    """Frame lying on the roof: X runs down the slope, Z out of it."""
    dy = math.degrees(math.atan2(roof(x, y + 1) - roof(x, y - 1), 2)); s = math.degrees(math.atan2(roof(x - 1, y) - roof(x + 1, y), 2))
    m = Matrix.Translation((side * x, y, roof(x, y))) @ Matrix.Rotation(R(dy), 4, "X") @ Matrix.Rotation(R(side * s), 4, "Y")
    return m @ Matrix.Translation((0, 0, lift)) @ Matrix.Rotation(R(spin), 4, "Z")


def stick(start, m):
    for o in p.pieces[start:]: o.matrix_basis = m @ o.matrix_basis


# hole with boards nailed over it
for dy, spin, c, L in ((-12.9, 5, "bread", 13), (-9.8, -9, "yellow", 12), (-6.4, 7, "tan", 13)):
    n = len(p.pieces)
    p.box((L, 2, .6), (0, 0, 0), c, bevel=.14, segments=1)
    for x in (-1, 1): p.cyl(.36, .3, (x * (L / 2 - .9), 0, .38), "charcoal", sides=5, bevel=0)
    stick(n, onroof(-1, 16.6, dy, .52, spin))
# a giant sticking plaster
n = len(p.pieces)
p.plate([(-6, -1.2), (-5.2, -2.1), (5.2, -2.1), (6, -1.2), (6, 1.2), (5.2, 2.1), (-5.2, 2.1), (-6, 1.2)], .5, (0, 0, 0), "skin", rot=(-90, 0, 0), bevel=.14, segments=1)
p.box((4.2, 4, .5), (0, 0, .12), "cream", bevel=.14, segments=1)
for x in (-3.9, 3.9):
    for y in (-.9, .9): p.cyl(.32, .2, (x, y, .25), "skinshade", sides=5, bevel=0, shade=False)
stick(n, onroof(-1, 18, 12, .45, 38))
# tin sheet and a quilt patch on the other side
n = len(p.pieces)
p.box((10, 9, .5), (0, 0, 0), "steel", bevel=.14, segments=1)
for k in range(4): p.box((9.8, .7, .5), (0, -3.3 + k * 2.2, .22), "lightgrey", bevel=0)
stick(n, onroof(1, 17, -13, .4, 8))
n = len(p.pieces)
p.box((7.6, 7.6, .5), (0, 0, 0), "blue", bevel=.14, segments=1)
for x, y in ((-1.8, -1.8), (1.8, 1.8)): p.box((3.4, 3.4, .4), (x, y, .12), "yellow", bevel=0, shade=False)
stick(n, onroof(1, 26, 7, .42, -12))
# ridge cap follows the sag
ys = [-24.9, -13, 0, 13, 25.4]
for y0, y1, c in zip(ys, ys[1:], ("darkred", "rose", "darkred", "rose")):
    a, b = roof(0, y0), roof(0, y1); L = math.hypot(y1 - y0, b - a)
    p.box((2.8, L + .35, 1.9), (0, (y0 + y1) / 2, (a + b) / 2 - .5), c, rot=(math.degrees(math.atan2(b - a, y1 - y0)), 0, 0), bevel=.35, segments=1)
# cream boards along the gable edges; the left one has slipped
LEN = math.hypot(33.4, TOP - EAVE)
for y in (-24.35, 24.95):
    for s in (-1, 1):
        slip = 1.3 if s < 0 and y < 0 else 0
        p.box((LEN, .7, 2.1), (s * 16.7, y, (TOP + EAVE) / 2 - .6 - slip * .35), "cream", rot=(0, s * (SLOPE + slip), 0), bevel=.18, segments=1)
# rafters and tie beams, seen from inside
for y in (-17, -5.5, 6, 17.5):
    r, e = roof(0, y), roof(33, y)
    for s in (-1, 1):
        p.box((34, 1, 1.3), (s * 15.7, y, (r + e) / 2 - 1.75), "wood", rot=(0, s * math.degrees(math.atan2(r - e, 33)), 0), bevel=0)
    p.box((61, 1.1, 1.3), (0, y, 16.8), "bread", rot=(0, rnd.uniform(-.25, .25), 0), bevel=0)
    p.box((1.1, .9, r - 18.4), (0, y, (r + 16.4) / 2), "wood", bevel=0)
# bulbs
for x, dz in ((-18, 0), (0, .2), (18, .1)):
    p.cyl(.15, 1.4, (x, 6, 17.4), "charcoal", sides=5, bevel=0)
    p.cyl(.5, .5, (x, 6, 16.75 + dz), "charcoal", sides=8, bevel=0)
    p.lathe([(.4, .7), (.75, .1), (.6, -.5), (0, -.8)], (x, 6, 15.95 + dz), "lemon", glow=True, sides=8, smooth=80)

# ---- chimney, bent like an old man
x, z, a = 19, 20.4, 0
bricks = []
for h, bend, c in ((5.4, 3, "rose"), (3.4, 15, "terracotta"), (3.2, -13, "rose")):
    a = bend; dx, dz = math.sin(R(a)) * h, math.cos(R(a)) * h
    p.box((3.9, 3.9, h + .9), (x + dx / 2, 10, z + dz / 2), c, rot=(0, a, 0), bevel=.25, segments=1)
    bricks.append((x + dx / 2, z + dz / 2, a)); x += dx; z += dz
p.box((5, 5, 1.1), (x, 10, z + .1), "darkgrey", rot=(0, -13, 0), bevel=.25, segments=1)
p.cyl(1.3, 1.4, (x - .2, 10, z + 1.1), "terracotta", rot=(0, -13, 0), top=1.05, sides=8, bevel=0)
for (bx, bz, a), dx, dz in ((bricks[1], -.8, .7), (bricks[1], .7, -.6), (bricks[2], .5, .2)):
    for s in (-1, 1): p.box((1.7, .5, .8), (bx + dx * s, 10 + s * 1.85, bz + dz), "coral", rot=(0, a, 0), bevel=0)

# ---- the fat hen that is to blame for the roof
n = len(p.pieces)
p.torus(2.5, .75, (0, 0, .5), "yellow", sides=10, ring=4, smooth=0)
p.ball((4.8, 5.8, 4.4), (0, 0, 2.5), "white", detail=2)
p.ball((2.6, 2.6, 3.4), (0, -2.1, 5), "white", rot=(12, 0, 0), detail=2)
p.ball((1.3, 2.8, 2.8), (0, 2.8, 3.9), "white", rot=(-30, 0, 0), detail=2)
for s in (-1, 1): p.ball((1.1, 3.4, 2.3), (s * 2.25, .3, 2.8), "lightgrey", rot=(-15, 0, s * 8), detail=1)
for y, z, d in ((-2.9, 6.5, 1), (-2.1, 6.9, 1.25), (-1.3, 6.5, 1)): p.ball((.6, d, d * 1.2), (0, y, z), "red", detail=1)
p.cyl(.5, 1.3, (0, -3.7, 4.9), "orange", rot=(100, 0, 0), top=0, sides=6, bevel=0)
p.ball((.6, .6, 1.1), (0, -3.25, 4.1), "red", detail=1)
eyes(p, .62, -3.05, 5.7, 1, (.2, .1))
HEN = Matrix.Scale(1.3, 4)
for o in p.pieces[n:]: o.matrix_basis = HEN @ o.matrix_basis
group(p, n, (0, 1, roof(0, 1) + .1), -28)

# ---- front: posts, lintel, crooked door, sign
for s, c in ((-1, "crust"), (1, "wood")):
    p.box((3.9, 1.9, 17.6), (s * 30, -23.4, 7.8), c, bevel=.3, segments=1)
    p.box((4.4, 2.4, 2), (s * 30, -23.4, 0), "grey", bevel=.3, segments=1)
for z, a in ((9.2, 6), (10.5, -5), (11.7, 3)): p.box((4.25, 2.25, .9), (-30, -23.4, z), "lightgrey", rot=(0, a, 0), bevel=0)   # tape
p.box((63, 1.6, 1.5), (0, -23.45, 16.6), "crust", bevel=0)
# the door: rolled up like a sleeping bag, and the last bit hangs crooked
n = len(p.pieces)
for k in range(6): p.cyl(1.2 if k % 2 else 1.28, 9.3, (-23 + k * 9.2, 0, 0), "mint" if k % 2 else "white", rot=(0, 90, 0), sides=10, bevel=0)
group(p, n, (0, -23.95, 16.15), tilt=(0, -.7))
n = len(p.pieces)
for k in range(6): p.box((9.2, .55 + k % 2 * .1, 2), (-23 + k * 9.2, 0, 1), "mint" if k % 2 else "white", bevel=0)
p.box((55.4, .95, .55), (0, 0, .25), "grey", bevel=.12, segments=1)
p.box((4.4, 1.3, .8), (2, -.1, .7), "red", bevel=.2, segments=1)
group(p, n, (0, -24, 14.05), tilt=(0, -2.1))

n = len(p.pieces)
p.box((28.6, .8, 5.6), (0, .6, 0), "darkbrown", bevel=0, shade=False)
for s, a in ((1, .4), (-1, -.5)): p.box((30.6, 1.5, 1.1), (0, .35, s * 3), "yellow", rot=(0, a, 0), bevel=.25, segments=1)
for s in (-1, 1):
    p.box((1.1, 1.6, 6.6), (s * 14.5, .35, 0), "amber", rot=(0, s * 1.5, 0), bevel=.25, segments=1)
    for t in (-1, 1): p.cyl(.4, .4, (s * 14.5, -.5, t * 2.9), "charcoal", rot=(90, 0, 0), sides=6, bevel=0)
group(p, n, (0, -25, 20.5), tilt=(0, -2.5))
# attic hole with somebody at home
p.cyl(1.45, .5, (0, -23.95, 26.3), "cream", rot=(90, 0, 0), sides=10, bevel=0)
p.cyl(1.1, .5, (0, -24.1, 26.3), "black", rot=(90, 0, 0), sides=10, bevel=0, shade=False)
eyes(p, .45, -24.33, 26.3, .85, (.3, -.7))

# ---- patches on the outside of the walls
for s, y, z, c, d in ((-1, -12, 8, "yellow", "tan"), (1, 9, 7, "tan", "mint")):
    for a, col, o in ((40, c, 0), (-38, d, .3)): p.box((.6, 9, 1.7), (s * (32.05 + o), y, z), col, rot=(a, 0, 0), bevel=0)
p.box((.5, 7, 6), (-31.95, 10, 11), "steel", rot=(7, 0, 0), bevel=.15, segments=1)
p.box((.5, 6, 7), (31.95, -11, 10), "blue", rot=(-6, 0, 0), bevel=.15, segments=1)
for y, z in ((-2.6, -2.1), (2.6, -2.1), (-2.6, 2.1), (2.6, 2.1)): p.cyl(.4, .5, (-32.1, 10 + y, 11 + z), "charcoal", rot=(0, 90, 0), sides=6, bevel=0)
for a, c, y in ((35, "yellow", 24.1), (-30, "coral", 24.4)): p.box((13, .6, 1.8), (-12, y, 9), c, rot=(0, a, 0), bevel=0)
p.box((8, .5, 7), (15, 24.05, 11), "teal", rot=(0, 6, 0), bevel=.15, segments=1)

# ---- on the walls inside: a dartboard nobody ever hit, a proud fish, big tools
for r, c, y in ((2.7, "darkbrown", 22.6), (2.3, "cream", 22.4), (1.6, "red", 22.2), (.8, "yellow", 22.0)):
    p.cyl(r, .5, (21.5, y, 12.2), c, rot=(90, 0, 0), sides=12, bevel=0, shade=False)
for x, z, c in ((18.2, 14.6, "lime"), (25.2, 13.4, "hotpink"), (24.2, 9.6, "cyan")):
    p.cyl(.16, 1.6, (x, 22.1, z), "lightgrey", rot=(90, 0, 0), sides=5, bevel=0); p.box((.9, .7, .9), (x, 21.3, z), c, rot=(0, 45, 0), bevel=0)
p.ball((8.6, .9, 5), (-21.5, 22.7, 12), "crust", detail=2)
p.ball((5.2, 1.5, 2.7), (-21.9, 22, 12), "cyan", detail=2)
p.plate([(0, 0), (1.9, 1.4), (1.4, 0), (1.9, -1.4)], .5, (-19.8, 22, 12), "blue", bevel=0)
p.ball((1, .6, 1), (-23.2, 21.4, 12.4), "white", detail=1, shade=False); p.ball((.5, .4, .5), (-23.2, 21.1, 12.4), "black", detail=1, shade=False)
p.torus(.4, .2, (-24.4, 21.8, 11.7), "coral", rot=(0, 75, 0), sides=6, ring=4)
for s in (-1, 1): p.box((.5, 13, 6.4), (s * 30.1, 4, 10.5), "cream" if s < 0 else "mint", bevel=.15, segments=1, shade=False)
p.box((.6, .9, 4.6), (-29.65, 1, 10), "red", bevel=.15, segments=1); p.box((.9, 3.2, 1.4), (-29.6, 1, 12.3), "darkgrey", bevel=.2, segments=1)
p.box((.6, .9, 3.8), (-29.65, 7, 10.2), "steel", bevel=.12, segments=1)
p.plate([(-1.3, 0), (1.3, 0), (1.5, 1.6), (.6, 2), (.5, .9), (-.5, .9), (-.6, 2), (-1.5, 1.6)], .6, (-29.65, 7, 11.5), "steel", rot=(0, 0, 90), bevel=0)
p.plate([(-4, -.3), (3, -1.2), (3.2, 1.1), (-4, .5)], .4, (29.7, 3, 10.4), "steel", rot=(0, 0, 90), bevel=0); p.box((.8, 2, 2.6), (29.6, 6.8, 10.4), "orange", bevel=.3, segments=1)

# ---- hulls
for s in (-1, 1):
    p.hull("box", (1.5, 46, 8), (s * 31, 0, 13), color="wood")
    p.hull("box", (4, 2, 17), (s * 30, -23.4, 8.5), color="crust")
p.hull("box", (63.5, 1, 8), (0, 23.4, 13), color="wood")
p.hull("box", (56, 2.2, 3.2), (0, -23.9, 15.6), color="steel")
for y, t in ((-23.45, .9), (23.4, 1)):
    for z0, z1 in ((17, 20), (20, 23), (23, 26)):
        p.hull("box", (2 * 33 * (TOP - 1 - z1) / (TOP - EAVE), t, z1 - z0), (0, y, (z0 + z1) / 2), color="bread")
p.hull("box", (30, 1, 6.6), (0, -24.7, 20.5), color="darkbrown")
# kit hulls cannot lean, so the roof is a stair that follows the boards; the upper half also follows the sag
for s in (-1, 1):
    for k in range(N):
        for y0, y1 in (((-25, 25),) if k > 4 else ((-25, -16), (-16, -7), (-7, 7), (7, 16), (16, 25))):
            xm = (k + .5) * STEP
            z = sum(roof(xm, y0 + (y1 - y0) * (i + .5) / 6) for i in range(6)) / 6 - (-.3 if k == 0 else .1)
            p.hull("box", (STEP, y1 - y0, 1.7), (s * xm, (y0 + y1) / 2, z - .85), color="terracotta")
p.hull("box", (4.4, 4.4, 12), (19.5, 10, 27), color="rose")
p.hull("ball", 5.4, (0, 1, roof(0, 1) + 2.6), color="white")
p.cull(lambda c, n: n.z < -.9 and c.z < -.2)
p.cull(lambda c, n: n.y > .9 and 22 < c.y < 23.2 and c.z < 16)      # backs of things on the wall
p.finish()


# ============================================================ the junk. Grass is at z = -1
G = -1
p = Piece("GarageJunk", budget=4500)

# ---- tyres, with a masked colleague inside
n = len(p.pieces)
for k, (dx, dy, a) in enumerate(((0, 0, 0), (.35, -.15, 3), (-.25, .2, -5))):
    p.lathe([(1.05, -.5), (2, -.72), (2.32, -.4), (2.32, .4), (2, .72), (1.05, .5), (1.05, -.5)], (dx, dy, .72 + k * 1.36), "charcoal" if k != 1 else "darkgrey", rot=(a, a, 0), sides=12, smooth=30)
p.ball((2.3, 2.1, 2), (-.2, .1, 4.5), "grey", detail=2)
p.ball((2.1, .9, .85), (-.2, -.65, 4.7), "black", detail=2, shade=False)
for s in (-1, 1):
    p.ball((.8, .5, .9), (-.2 + s * .8, .1, 5.4), "darkgrey", detail=1)
    p.ball((.7, .8, .6), (-.2 + s * 1.2, -1.2, 4.1), "lightgrey", detail=1)
eyes(p, .45, -1.02, 4.75, .72, (.5, 0), mid=-.2)
p.ball((.9, .9, .6), (-.2, -1.1, 4.2), "lightgrey", detail=1); p.ball(.35, (-.2, -1.5, 4.3), "black", detail=1)
group(p, n, (-36, -17, G), 25)
p.hull("cyl", (4.5, 4.2), (-36, -17, G + 2.1), color="charcoal")

# ---- oil drums, one leaking something it should not
p.plate(blob(3.6, 2.4, 3), .24, (36.2, -19.3, G + .06), "slime", rot=(-90, 0, 0), bevel=0, shade=False)
for x, y, c, band, tilt in ((35.5, -18, "blue", "sky", (4, 0)), (35.5, -13.5, "darkorange", "amber", (0, 0)), (39, -16, "red", "coral", (0, 5))):
    n = len(p.pieces)
    p.lathe([(1.5, 0), (1.5, 4.4), (1.25, 4.5), (1.25, 4.2), (0, 4.2)], color=c, sides=12, smooth=30)
    for z in (1.4, 3): p.cyl(1.66, .5, (0, 0, z), band, sides=12, bevel=0)
    p.cyl(.35, .3, (.6, .4, 4.3), "charcoal", sides=5, bevel=0)
    group(p, n, (x, y, G - .1), 20, tilt)
    p.hull("cyl", (3.2, 4.4), (x, y, G + 2.2), color=c)
p.plate([(-.35, 1.2), (.4, 1.2), (.45, -.2), (.25, -1.9), (-.3, -1.9), (-.25, -.6)], .3, (35.5, -19.55, G + 1.9), "slime", bevel=0, shade=False)

# ---- the car. It will run again one day
n = len(p.pieces)
p.box((6, 12.6, 1.9), (0, 0, 2.9), "darkorange", bevel=.5, segments=2)
p.box((5.5, 4, 1), (0, -4, 4), "orange", rot=(2, 0, 0), bevel=.35, segments=1)
p.box((5.4, 6, 2.3), (0, 1.2, 4.9), "teal", bevel=.25, segments=1, taper=.86)
p.box((5.2, 5.7, .7), (0, 1.2, 6.2), "darkorange", bevel=.25, segments=1)
for s in (-1, 1):
    for y in (-.2, 2.6): p.box((.4, 2.1, 1.3), (s * 2.5, y, 5), "navy", rot=(0, -s * 8, 0), bevel=0, shade=False)
    p.box((.3, 3, 1.7), (s * 2.98, .2, 3), "sky" if s < 0 else "yellow", bevel=.1, segments=1)
    p.box((1, .4, .6), (s * 2.1, 6.25, 3.1), "red", bevel=0)
p.box((4.2, .4, 1.4), (0, -1.75, 5), "navy", rot=(-8, 0, 0), bevel=0, shade=False)
p.box((4, .4, 1.2), (0, 4.1, 5), "navy", rot=(8, 0, 0), bevel=0, shade=False)
p.cyl(.85, .6, (-1.9, -6.3, 3.4), "lemon", rot=(90, 0, 0), sides=10, bevel=0, shade=False)            # tired eyes
p.cyl(.42, .3, (-1.75, -6.6, 3.25), "black", rot=(90, 0, 0), sides=8, bevel=0, shade=False)
p.box((2, .7, .8), (-1.9, -6.4, 4), "darkorange", rot=(0, -12, 0), bevel=.12, segments=1)
p.tube([(1.9, -6, 3.3), (2.1, -6.9, 3.1), (2.2, -6.9, 1.9)], .16, color="charcoal", sides=5, steps=2)
p.cyl(.85, .6, (2.2, -7, 1.5), "lemon", rot=(75, 0, 12), sides=10, bevel=0, shade=False)
p.cyl(.42, .3, (2.15, -7.3, 1.35), "black", rot=(75, 0, 12), sides=8, bevel=0, shade=False)
p.box((5.8, .7, .8), (.1, -6.4, 2.1), "steel", rot=(0, 7, 0), bevel=.2, segments=1)                   # mouth, drooping
p.box((5.8, .7, .8), (0, 6.4, 2.2), "steel", bevel=0)
for x, y, turn in ((-2.1, -4, 0), (2.1, -4, 10), (2.1, 4, -8)):
    for k, c in enumerate(("terracotta", "rose", "terracotta")):
        p.box((2.3, 1.7, .78), (x, y, .38 + k * .72), c, rot=(0, 0, turn + k * 22 - 20), bevel=0)
p.cyl(1.5, 1, (-2.75, 4, 1.45), "charcoal", rot=(0, 90, 0), sides=12, bevel=.2, segments=1)
p.cyl(.7, .3, (-3.3, 4, 1.45), "lightgrey", rot=(0, 90, 0), sides=8, bevel=0)
for x, y, d in ((-1.3, -4.3, 1.7), (.2, -3.6, 2.2), (1.4, -4.5, 1.5)): p.ball((d, d, d * .9), (x, y, 4.7), "green", detail=1, smooth=0)
for x, y, z, c in ((-1.3, -4.7, 5.45, "hotpink"), (.3, -3.9, 5.8, "yellow"), (1.5, -4.8, 5.35, "white")):
    p.ball((1, 1, .6), (x, y, z), c, detail=1); p.ball(.4, (x, y, z + .3), "orange", detail=1)
p.tube([(2.2, 4.4, 3.6), (2.3, 4.8, 7), (2.5, 5.6, 8.6)], .15, color="charcoal", sides=5, steps=2)     # aerial
group(p, n, (-40, 3, G), 11.5)
p.hull("box", (6, 12.8, 3.9), (-40, 3, G + 1.95), color="darkorange", turn=11.5)
p.hull("box", (5.4, 6, 2.7), (-40 - 1.2 * math.sin(R(11.5)), 3 + 1.2 * math.cos(R(11.5)), G + 5.2), color="teal", turn=11.5)

# ---- warning sign (text board is flat at y = -28.5)
n = len(p.pieces)
p.box((.9, .9, 9.4), (0, .75, -3), "crust", bevel=0)
p.box((10, .7, 5.4), (0, .4, 0), "red", bevel=.3, segments=1)
p.box((9.1, .3, 4.5), (0, .17, 0), "cream", bevel=0, shade=False)
for x in (-4.65, 4.65):
    for z in (-2.35, 2.35): p.cyl(.32, .3, (x, 0, z), "charcoal", rot=(90, 0, 0), sides=6, bevel=0)
group(p, n, (19, -28.5, 6.4), tilt=(0, 4))
p.hull("box", (1, 1, 5.4), (19.2, -27.8, G + 2.4), color="crust")
p.hull("box", (10, .8, 5.6), (19, -28.1, 6.4), color="red")

# ---- deckchair with slippers
n = len(p.pieces)
for s in (-1, 1):
    p.box((.4, 6.4, .5), (s * 1.9, .2, 2.4), "tan", rot=(48, 0, 0), bevel=0)
    p.box((.4, 5.2, .5), (s * 1.6, .1, 1.7), "bread", rot=(-40, 0, 0), bevel=0)
for y, z in ((-1.9, .1), (2.3, 4.7)): p.box((4.4, .5, .5), (0, y, z + .2), "tan", rot=(48, 0, 0), bevel=0)
prof = [(-1.85, .5), (-.9, .75), (.4, 1.9), (1.4, 3.4), (2.25, 4.95)]
for k in range(5):
    bm = bmesh.new(); x0, x1 = -1.6 + k * .64, -1.6 + (k + 1) * .64
    up = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (x0, x1)]
    dn = [[bm.verts.new((x, y + .2, z - .25)) for y, z in prof] for x in (x0, x1)]
    for i in range(4):
        bm.faces.new((up[0][i], up[1][i], up[1][i + 1], up[0][i + 1])); bm.faces.new((dn[0][i], dn[0][i + 1], dn[1][i + 1], dn[1][i]))
        for q in (0, 1): bm.faces.new((up[q][i], up[q][i + 1], dn[q][i + 1], dn[q][i]))
    p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="red" if k % 2 == 0 else "white", smooth=0)
p.ball((2.6, .9, 1.2), (0, 1.75, 4.6), "yellow", rot=(48, 0, 0), detail=1)
for s, a in ((-1, 12), (1, -20)):                                                                    # bunny slippers
    q = len(p.pieces)
    p.ball((1.2, 2.1, 1), (0, 0, .4), "pink", detail=1)
    for t in (-1, 1): p.ball((.3, .4, 1.2), (t * .25, -.1, 1.1), "pink", rot=(-25, t * 12, 0), detail=1); p.ball(.26, (t * .25, -.75, .7), "black", detail=1, shade=False)
    p.ball(.3, (0, -.95, .5), "hotpink", detail=1)
    group(p, q, (s * .95, -3.4, 0), a)
group(p, n, (-20, -28.2, G), -14)
p.hull("box", (4.2, 4.6, 2.6), (-20, -28.2, G + 1.3), color="red", turn=-14)

# ---- garden gnome on guard duty, fast asleep
n = len(p.pieces)
for s in (-1, 1): p.ball((1, 1.5, .8), (s * .55, -.3, .35), "darkbrown", detail=1, smooth=60)
p.lathe([(1.1, .4), (1.35, 1.1), (1.05, 2.3), (.7, 2.8)], color="blue", sides=10)
p.cyl(1.45, .45, (0, 0, 1.2), "darkbrown", sides=10, bevel=0); p.box((.6, .3, .55), (0, -1.42, 1.2), "gold", bevel=0)
p.ball((1.9, 1.8, 1.7), (0, 0, 3.1), "skin", detail=2)
p.plate([(-1, .8), (1, .8), (.95, -.1), (.4, -1), (0, -1.5), (-.4, -1), (-.95, -.1)], .6, (0, -.8, 2.7), "white", rot=(-8, 0, 0), bevel=.15, segments=1)
p.ball(.65, (0, -1.1, 3.3), "coral", detail=1)
for s in (-1, 1):
    p.box((.5, .25, .22), (s * .5, -1, 3.42), "darkbrown", rot=(0, s * 12, 0), bevel=0, shade=False)
    p.ball((.7, .8, 1.6), (s * 1.25, -.2, 2), "blue", rot=(0, -s * 18, 0), detail=1)
    p.ball(.6, (s * 1.45, -.5, 1.3), "skin", detail=1)
p.lathe([(1.15, 3.7), (.95, 4.3), (.5, 5.3)], color="red", sides=10)
p.tube([(0, 0, 5.1), (.2, 0, 5.9), (1, 0, 6.1), (1.5, 0, 5.4)], [.56, .42, .3, .18], color="red", sides=8, steps=2)
p.ball(.65, (1.55, 0, 5.2), "white", detail=1)
p.ball(1.2, (.75, -1.5, 3.15), "sky", detail=1)                                                       # snore bubble
group(p, n, (26.5, -27.6, G), 14, (0, -7))
p.hull("cyl", (2.6, 4.6), (26.5, -27.6, G + 2.3), color="red")

# ---- washing line: spotted pants and the lost sock
for y, a in ((-7, 5), (11, -4)):
    p.box((.8, .8, 9.6), (36.5, y, G + 4.4), "crust", rot=(a, 0, 0), bevel=.18, segments=1)
    p.box((2.6, .6, .6), (36.5, y - math.sin(R(a)) * 4.2, G + 8.6), "crust", bevel=.12, segments=1)
    p.hull("box", (1, 1, 9), (36.5, y, G + 4.5), color="crust")
p.tube([(36.5, -7.4, G + 8.7), (36.5, 2, G + 7.7), (36.5, 11.3, G + 8.7)], .14, color="cream", sides=4, steps=3)
n = len(p.pieces)
p.plate([(-3, 0), (3, 0), (3.3, -4.2), (.9, -4.5), (0, -2.8), (-.9, -4.5), (-3.3, -4.2)], .5, (0, 0, 0), "white", bevel=.14, segments=1)
p.box((6.3, .7, .8), (0, 0, -.2), "red", bevel=0)
heart = [(0, -.75), (.75, .1), (.7, .55), (.35, .65), (0, .3), (-.35, .65), (-.7, .55), (-.75, .1)]
for x, z in ((-1.8, -1.5), (1.7, -1.7), (-2, -3.3), (2.1, -3.4), (0, -2)): p.plate(heart, .66, (x, 0, z), "hotpink", bevel=0, shade=False)
group(p, n, (36.5, 0, G + 8.1), 90, (0, 3))
n = len(p.pieces)
p.plate([(-.8, 0), (.8, 0), (.8, -2.6), (2.1, -3.2), (2.3, -4.2), (1.6, -4.7), (-.2, -4.5), (-.8, -3.6)], .7, (0, 0, 0), "yellow", bevel=.2, segments=1)
for z, c in ((-.45, "blue"), (-1.5, "blue"), (-2.4, "blue")): p.box((1.75, .85, .55), (0, 0, z), c, bevel=0)
p.ball((1.5, 1.15, 1.4), (1.75, 0, -3.95), "blue", detail=1)
group(p, n, (36.5, 6.6, G + 8.3), 90, (0, -6))
for y in (-2.5, 2.5, 6.6): p.box((1, .45, 1), (36.5, y, G + 8.2), "lime", bevel=0)
p.cull(lambda c, n: n.z < -.9 and c.z < G + .15)
p.finish()
