"""Safe yard: the shop where players pick a safe. Red and white fairground, hazard tape, steel."""
import math
import bpy, bmesh
from mathutils import Matrix
from kit import Piece

R = math.radians


def rounded(w, h, r, n, cx=0, cz=0):
    """Rounded rectangle, counter-clockwise. r = 0 gives square corners."""
    out = []
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = R(90 * k + 90 * i / n)
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cz + sz * (h / 2 - r) + r * math.sin(a)))
    return out


def loft(p, loops, color, n=2, ring=False, up=False, **kw):
    """Skin over rounded rectangles (w, h, corner radius, depth[, cx, cz]). ring=True joins the last to the
    first (frames), otherwise the ends are closed. Depth runs along Y, or along Z with up=True."""
    bm = bmesh.new(); rows = []
    for w, h, r, d, *c in loops:
        rows.append([bm.verts.new((x, y, d) if up else (x, d, y)) for x, y in rounded(w, h, r, n, *c)])
    m = len(rows[0])
    for a, b in zip(rows, rows[1:] + ([rows[0]] if ring else [])):
        for i in range(m): bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    if not ring: bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    return p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, **kw)


def frame(p, W, H, w, h, front, back, color, r=.8, c=.2, n=2, cz=0, inner=0, **kw):
    """Bevelled picture frame round an open w x h rectangle (never covers any of it)."""
    return loft(p, [(W, H, r, back, 0, cz), (W, H, r, front + c, 0, cz), (W - 2 * c, H - 2 * c, max(r - c, .02), front, 0, cz),
                    (w + 2 * c, h + 2 * c, 0, front, 0, cz), (w, h, 0, front + c, 0, cz), (w, h, 0, back, 0, cz)], color, n=n, ring=True, **kw)


def faces(p, polys, color, **kw):
    """Painted shapes: single faces, each listed counter-clockwise as seen from outside."""
    me = bpy.data.meshes.new("paint"); v, f = [], []
    for q in polys: f.append(list(range(len(v), len(v) + len(q)))); v += q
    me.from_pydata(v, [], f)
    if kw.get("smooth"):                    # share corners so it shades round
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    return p.add(bpy.data.objects.new("paint", me), color, **{"shade": False, "smooth": 0, **kw})


def bulbs(p, at, r, y, color, side=-1, sides=6, tall=.8, **kw):
    """Fairground bulbs on a sign that faces -Y (side=-1) or +Y (side=1). Open at the back. One mesh."""
    out = []
    for x, z in at:
        ring = lambda q, d: [(x - side * q * math.cos(a), y + side * d, z + q * math.sin(a)) for a in (2 * math.pi * (i + .5) / sides for i in range(sides))]
        a, b, tip = ring(r, 0), ring(r * .8, r * tall * .62), (x, y + side * r * tall, z)
        for i in range(sides):
            j = (i + 1) % sides
            out += [[a[i], a[j], b[j], b[i]], [b[i], b[j], tip]]
    return faces(p, out, color, smooth=80, **kw)


def around(w, h, nx, nz, cz=0):
    """Evenly spaced points on the sides of a rectangle, corners left out."""
    out = [(-w / 2 + w * (i + 1) / (nx + 1), cz + h / 2) for i in range(nx)] + [(w / 2, cz + h / 2 - h * (i + 1) / (nz + 1)) for i in range(nz)]
    return out + [(-x, 2 * cz - z) for x, z in out]


def cut(outline, d):
    """Cut every corner of an outline by d, so it looks soft for few triangles."""
    out = []
    for i, (x, z) in enumerate(outline):
        for q in (outline[i - 1], outline[(i + 1) % len(outline)]):
            L = math.hypot(q[0] - x, q[1] - z); out.append((x + (q[0] - x) * d / L, z + (q[1] - z) * d / L))
    return out


SPOTS = (-32.5, -19.5, -6.5, 6.5, 19.5, 32.5)


def quad(a, b, c, d, z):
    return [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]


# ---- deck: blue steel plates, hazard border, a red and white target under every stand
p = Piece("YardFloor", budget=900)
loft(p, [(83.6, 21.6, 1.4, -.1), (83.6, 21.6, 1.4, .02)], "navy", up=True, shade=False)
loft(p, [(84, 22, 1.6, -.1), (84, 22, 1.6, .02), (83.8, 21.8, 1.5, .1), (81.6, 19.6, .4, .1), (81.6, 19.6, .4, -.05)], "yellow", ring=True, up=True, shade=False)
xs = [-40.65] + [-32.5 + 6.5 * k for k in range(11)] + [40.65]
for odd in (0, 1):
    faces(p, [quad(xs[i] + .12, xs[i + 1] - .12, -9.65 + 6.45 * j + .1, -3.25 + 6.45 * j - .1, .09)
              for i in range(12) for j in range(3) if (i + j) % 2 == odd], ("storm", "darkblue")[odd])
tape = []
for k in range(24):
    x = -39.1 + k * 3.4
    for y in (-10.38, 10.38): tape.append([(x - .95, y - .47, .15), (x + .15, y - .47, .15), (x + .95, y + .47, .15), (x - .15, y + .47, .15)])
for k in range(6):
    y = -8.2 + k * 3.28
    for x in (-41.38, 41.38): tape.append([(x + .47, y - .95, .15), (x + .47, y + .15, .15), (x - .47, y + .95, .15), (x - .47, y - .15, .15)])
faces(p, tape, "black")
circle = lambda x, r: [(x + r * math.cos(2 * math.pi * k / 20), 1 + r * math.sin(2 * math.pi * k / 20), .15) for k in range(20)]
rings = []
for x in SPOTS:
    a, b = circle(x, 6.2), circle(x, 5.3)
    rings += [[a[k], a[(k + 1) % 20], b[(k + 1) % 20], b[k]] for k in range(20)]
faces(p, rings, "white"); faces(p, [circle(x, 5.3) for x in SPOTS], "red")
faces(p, [q for x in (-26, -13, 0, 13, 26) for q in (                    # this way to the lift
    [(x, -9.2, .15), (x + 1.7, -7.6, .15), (x + 1.7, -6, .15), (x, -7.6, .15)],
    [(x, -9.2, .15), (x, -7.6, .15), (x - 1.7, -6, .15), (x - 1.7, -7.6, .15)])], "lime")
p.cull(lambda c, n: n.z < -.9)
p.hull("box", (84, 22, .25), (0, 0, .025), color="storm", ghost=True)
p.finish()

# ---- stand: bolted steel plate, dark band for the game's glowing ring
p = Piece("YardStand", budget=400)
loft(p, [(9.1, 9.1, 1.1, 0), (9.4, 9.4, 1.2, .2), (9.4, 9.4, 1.2, .5), (8.86, 8.86, .9, .74)], "steel", up=True)
loft(p, [(8.9, 8.9, .9, .6), (8.9, 8.9, .9, 1.3)], "charcoal", up=True, shade=False)
loft(p, [(9.0, 9.0, .9, 1.22), (9.2, 9.2, 1.0, 1.3), (9.0, 9.0, .9, 1.43)], "steel", up=True)
loft(p, [(7.2, 7.2, 1.4, 1.35), (7.2, 7.2, 1.4, 1.5)], "lightgrey", up=True, shade=False)
for x in (-3.85, 3.85):
    for y in (-3.85, 3.85): p.cyl(.42, .2, (x, y, 1.4), "darkgrey", sides=6, bevel=0, shade=False)
side = [p.cyl(.3, .3, (x, -4.65, .35), "gold", rot=(90, 0, 0), sides=6, bevel=0) for x in (-2.4, 2.4)]
p.spin(4, *side)
p.cull(lambda c, n: n.z < -.9 or (c.z > .55 and c.z < .8 and n.z > .9) or (c.z < .5 and c.x * n.x + c.y * n.y < -1))
p.finish()

# ---- awning, posts and the big two-sided sign
p = Piece("YardAwning", budget=3500)
slope = math.atan2(2, 8)
arch = [(-3, 0), (-1.6, .33), (0, .45), (1.6, .33), (3, 0)]
scallop = [(x, z - .06) for x, z in arch[::-1]] + [(-2.75, -.75), (-1.6, -1.2), (0, -1.4), (1.6, -1.2), (2.75, -.75)]
for k in range(14):
    x, c = -39 + 6 * k, "red" if k % 2 == 0 else "white"
    sheet = []
    top = lambda q, y: (x + q[0], y, 15.4 - y / 4 - .45 + q[1])
    low = lambda q, y: (x + q[0], y, 15.4 - y / 4 - .75 + q[1])
    for a, b in zip(arch, arch[1:]):
        sheet += [[top(a, -4), top(b, -4), top(b, 4), top(a, 4)], [low(a, 4), low(b, 4), low(b, -4), low(a, -4)]]
    faces(p, sheet, c, smooth=50)
    for y in (-3.85, 3.85):
        p.plate(scallop, .3, (x, y, 15.4 - abs(y) / y * 4 / 4 - .45), c, bevel=0, smooth=30)
for x in SPOTS:
    p.cyl(.55, 15.2, (x, 0, 7.6), "white", sides=8, bevel=0)
    p.cyl(1.0, 1.0, (x, 0, .5), "gold", top=.75, sides=8, bevel=0)
    for z in (3.2, 7.2, 11.2): p.cyl(.66, 1.6, (x, 0, z), "red", sides=8, bevel=0)
for x in (-19.5, -6.5, 6.5, 19.5): p.box((1.5, 1.5, 2.6), (x, 0, 15.8), "gold", bevel=.2, segments=1)
loft(p, [(45, 8.6, .3, -.1, 0, 21.5), (45, 8.6, .3, .1, 0, 21.5)], "navy", shade=False)
loft(p, [(47, 10.4, 1.3, 1.0, 0, 21.5), (46.5, 9.9, 1.1, 1.3, 0, 21.5), (44, 7.6, 0, 1.3, 0, 21.5),
         (44, 7.6, 0, -1.3, 0, 21.5), (46.5, 9.9, 1.1, -1.3, 0, 21.5), (47, 10.4, 1.3, -1.0, 0, 21.5)], "gold", ring=True)
ring = around(45.3, 8.8, 11, 2, 21.5) + [(sx * 22.6, 21.5 + sz * 4.4) for sx in (-1, 1) for sz in (-1, 1)]
for s in (-1, 1):
    bulbs(p, ring[::2], .56, s * 1.25, "lemon", side=s, glow=True)
    bulbs(p, ring[1::2], .56, s * 1.25, "red", side=s)
tilt = Matrix.Rotation(-slope, 3, 'X')                                              # sticking plaster where a safe came through
for a, z in ((40, 14.92), (-50, 15.0)):
    p.box((3.2, 1.2, .4), (-27, 2.2, z), "skin", bevel=.1, segments=1).rotation_euler = (tilt @ Matrix.Rotation(R(a), 3, 'Z')).to_euler()
p.cull(lambda c, n: n.z < -.9 and c.z < .05)
for x in SPOTS: p.hull("cyl", (1.1, 15), (x, 0, 7.5), color="white", ghost=True)
p.hull("box", (84, 8, .8), (0, 0, 15.2), color="red", ghost=True)
p.hull("box", (47, 1.4, 10.4), (0, 0, 21.5), color="gold", ghost=True)
p.finish()

# ---- side fence, one board knocked crooked and patched up
p = Piece("YardFence", budget=500)
for k, y in enumerate((-8.9, -3, 3, 8.9)):
    p.box((1.2, 1.2, 4.6), (0, y, 2.3), "charcoal" if k % 2 else "yellow", bevel=.18, segments=1)
    p.box((1.1, 1.1, .55), (0, y, 4.72), "yellow" if k % 2 else "charcoal", taper=.7, bevel=0)
for z, turn in ((1.75, 0), (3.6, 1.6)):
    p.box((.7, 18.3, 1.45), (0, 0, z), "yellow", rot=(turn, 0, 0), bevel=.12, segments=1, shade=False)
    tape = []
    for k in range(7):
        y = -7.5 + k * 2.5
        q = [(y - .95, -.58), (y + .1, -.58), (y + .95, .58), (y - .1, .58)]
        tape += [[(.4, a, b) for a, b in q], [(-.4, a, b) for a, b in q[::-1]]]
    faces(p, tape, "black").location = (0, 0, z)
    p.pieces[-1].rotation_euler = (R(turn), 0, 0)
p.cull(lambda c, n: n.z < -.9 and c.z < .05)
p.hull("box", (1.2, 19, 5), (0, 0, 2.5), color="yellow")
p.finish()

# ---- how to play: crooked planks, and a glove reaching over to point at it. Read from +Y
p = Piece("HelpSign", budget=900)
loft(p, [(17.8, 12.8, .5, -.55, 0, 9.5), (17.8, 12.8, .5, -.22, 0, 9.5)], "navy", shade=False)
p.box((19.4, 1.2, 1.6), (0, .35, 16.25), "yellow", rot=(0, -1.4, 0), bevel=.2, segments=1)
p.box((19.0, 1.2, 1.5), (0, .35, 2.75), "yellow", rot=(0, 1.2, 0), bevel=.2, segments=1)
p.box((1.5, 1.0, 14.2), (-9.15, .3, 9.4), "amber", rot=(0, .9, 0), bevel=.2, segments=1)
p.box((1.5, 1.0, 14.2), (9.15, .3, 9.4), "amber", rot=(0, 1.0, 0), bevel=.2, segments=1)
bulbs(p, [(-8.9, 16.5), (8.9, 16.0), (-8.9, 2.6), (8.9, 2.95)], .4, .9, "charcoal", side=1, tall=.6)
for x, t in ((-6, 2), (6, -1.5)):
    p.box((1.3, 1.1, 15.4), (x, -.9, 7.78), "red", rot=(0, t, 0), bevel=.2, segments=1)
    p.box((2.4, 2.2, .7), (x - math.sin(R(t)) * 7.4, -.8, .35), "charcoal", bevel=.15, segments=1)
p.box((15, .7, 1.1), (0, -.75, 9), "amber", rot=(0, 24, 0), bevel=0)
p.tube([(6.1, -1.4, 10.6), (9.9, -1.6, 14.5), (10.2, -.7, 18.6), (7.6, 0, 21.6), (4.6, .3, 21.4)], .75, color="blue", sides=7, steps=2)
hand = (3.4, .4, 20.4)
at = lambda x, y, z: (hand[0] + x, hand[1] + y, hand[2] + z)
p.cyl(1.05, .8, at(.95, 0, .8), "gold", rot=(0, 55, 0), sides=9, bevel=0)
p.ball((2.7, 1.8, 2.6), at(0, 0, 0), "white", rot=(0, 20, 0), detail=2)
p.tube([at(.3, .1, -.6), at(.35, .1, -2), at(.3, .1, -3.2)], [.55, .52, .42], color="white", sides=7, steps=1)
for k in range(3): p.ball((.85, 1.5, 1.2), at(-.45 - k * .5, .2, -1.0 + k * .32), "white", detail=1, smooth=80)
p.tube([at(.8, .2, -.2), at(1.6, .4, -.9), at(1.7, .4, -1.6)], [.5, .45, .35], color="white", sides=6, steps=1)
p.cull(lambda c, n: n.z < -.9 and c.z < .05)
for x in (-6, 6): p.hull("box", (1.4, 1.2, 9), (x, -.9, 4.5), color="red", ghost=True)
p.hull("box", (19, 1.4, 14.6), (0, 0, 9.5), color="navy", ghost=True)
p.finish()

# ---- the arrow over the free safe
p = Piece("StartArrow", budget=200)
W = [(0, 0), (5.35, 5.35), (5.5, 5.75), (5.2, 6), (3.45, 6), (3.45, 10.7), (3.15, 11)]       # right half, from the tip up
G = [(0, .8), (4.55, 5.35), (4.35, 5.55), (3.1, 5.55), (3.1, 10.5), (3.0, 10.62)]
whole = lambda half: half + [(-x, z) for x, z in half[:0:-1]]
p.plate(whole(W), 1.2, color="white", bevel=0)
p.plate(whole(G), 1.8, color="green", bevel=.08, segments=1, shade=False)
p.hull("box", (7.6, 1.8, 5.6), (0, 0, 8.2), color="green", ghost=True)
p.finish()
