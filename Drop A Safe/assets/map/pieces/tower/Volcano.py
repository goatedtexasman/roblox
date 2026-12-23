"""VOLCANO floor and the storey above it: plum-brown rock over glowing lava."""
import math, random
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


def inset(poly, gaps):
    """Move every edge of a convex counter-clockwise polygon inwards; gaps[i] is for edge i -> i+1."""
    n, lines = len(poly), []
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy); g = gaps[i]
        lines.append((ax - dy / L * g, ay + dx / L * g, dx, dy))
    out = []
    for i in range(n):
        x1, y1, a, b = lines[i - 1]; x2, y2, c, d = lines[i]
        t = ((x2 - x1) * d - (y2 - y1) * c) / (a * d - b * c)
        out.append((x1 + a * t, y1 + b * t))
    return out


def slabs(count, size, gap, seed, wobble):
    """Irregular four-cornered rock plates over x 0..size, y -size..0, straight along the outside."""
    rnd, s = random.Random(seed), size / count
    edge = [0] + [s * i + rnd.uniform(-1, 1) * wobble * .7 for i in range(1, count)] + [size]
    v = {}
    for i in range(count + 1):
        for j in range(count + 1):
            x, y = s * i, s * j
            if j in (0, count): x = edge[i]
            if i in (0, count): y = edge[j]
            if 0 < i < count and 0 < j < count: x += rnd.uniform(-1, 1) * wobble; y += rnd.uniform(-1, 1) * wobble
            v[i, j] = (x, y - size)
    for i in range(count):
        for j in range(count):
            yield i, j, inset([v[i, j], v[i + 1, j], v[i + 1, j + 1], v[i, j + 1]], [gap] * 4)


def ring(p, outer, inner, back, front, color, lip=.25, **kw):
    """Frame facing -Y: outline points (x, z), a chamfered outside and an open middle."""
    bm = bmesh.new(); n = len(outer)
    cx = sum(q[0] for q in outer) / n; cz = sum(q[1] for q in outer) / n
    loops = [[bm.verts.new((x, back, z)) for x, z in outer],
             [bm.verts.new((cx + (x - cx) * (1 - lip / 4), front, cz + (z - cz) * (1 - lip / 6))) for x, z in outer],
             [bm.verts.new((x, front, z)) for x, z in inner], [bm.verts.new((x, back, z)) for x, z in inner]]
    for a, b in zip(loops, loops[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    # open at the back, so point the faces outwards by hand
    me = p._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, **{"smooth": 25, **kw})
    if sum(f.normal.y * f.area for f in me.data.polygons) > 0: me.data.flip_normals()
    return me


def decal(p, outline, lift, at, rot=(0, 0, 0), color="lava", glow=True):
    """Flat shape [(x, z), ...] facing -Y without a back, for things that sit on a wall."""
    bm = bmesh.new(); n = len(outline)
    a = [bm.verts.new((x, -lift, z)) for x, z in outline]; b = [bm.verts.new((x, .1, z)) for x, z in outline]
    bm.faces.new(a)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    o = p._mesh(bm, at, rot, (1, 1, 1), color=color, glow=glow)
    if sum(q.normal.y * q.area for q in o.data.polygons) > 0: o.data.flip_normals()
    return o


def buried(c, balls):
    """Is the point well inside one of the balls [(x, y, z, diameter)]?"""
    return any((c.x - x) ** 2 + (c.y - y) ** 2 + (c.z - z) ** 2 < (d * .44) ** 2 for x, y, z, d in balls)


def drip(p, at, L, r, **kw):
    return p.lathe([(0, -L - r), (r * .85, -L - r * .5), (r, -L), (r * .72, -L * .45), (r * .78, 0)], at, "lava", glow=True, sides=8, **kw)


# ---- floor: rock plates floating on lava that runs over the edge
p = Piece("VolcanoSlab", budget=1800)
p.box((26.2, 26.2, .4), (13.1, -13.1, -.32), "lava", glow=True, bevel=0)
tones = ["brown", "darkpurple", "plum", "darkbrown", "plum", "brown"]
for i, j, q in slabs(4, 26, .2, 11, 1.5):
    p.plate(q, .5, (0, 0, -.25), tones[(i * 2 + j * 3 + i * j) % 6], rot=(-90, 0, 0), bevel=.13, segments=1, shade=False)
hazard(p)
p.box((28, 28, 2.4), (14, -14, -1.85), "darkbrown", bevel=.3, segments=1)
p.box((27, 27, .3), (13.5, -13.5, -3.0), "lava", glow=True, bevel=0)
for i, j, q in slabs(3, 27.6, .45, 5, 1.6):                              # plates seen from below
    p.plate(q, .5, (0, 0, -3.1), "plum" if (i + j) % 2 else "brown", rot=(-90, 0, 0), bevel=0)
rnd = random.Random(3)
for side in (0, 1):
    put = (lambda t, o=27.2: (t, -o)) if side == 0 else (lambda t, o=27.2: (o, -t))
    p.box((28.3, .9, 1.1) if side == 0 else (.9, 28.3, 1.1), (14.2, -27.95, -1.03) if side == 0 else (27.95, -14.2, -1.03), "lava", glow=True, bevel=.25, segments=1)
    for k in range(5):
        t = 2.9 + k * 5.6
        L = ([2.6, 5.9, 2.2, 6.6, 3.6] if side == 0 else [4.6, 2.2, 6.4, 3.0, 5.0])[k]
        drip(p, (*put(t), -1.1), L, [1.0, 1.2, .85, 1.25, 1.0][(k + side) % 5])
        if k < 4:                                                          # crags between the drips
            h = rnd.uniform(2.6, 3.8)
            p.box((2.7, 1.9, h) if side == 0 else (1.9, 2.7, h), (*put(t + 2.8, 27.2), -1.45 - h / 2), "darkbrown" if k % 2 else "plum",
                  rot=(180, rnd.uniform(-6, 6), 0), taper=.5, bevel=0)
p.cull(lambda c, n: -1.9 < c.z < -.12 and abs(n.z) < .3 and c.x < 25.9 and c.y > -25.9)
p.cull(lambda c, n: c.z < -.3 and c.z > -.6 and n.z < -.5)
p.cull(lambda c, n: -3.0 < c.z < -.6 and abs(n.z) > .9 and c.x < 26 and c.y > -26 and not (-3.2 < c.z < -3.1))
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.6 and n.z > .5)
p.cull(lambda c, n: (c.x < .02 and n.x < -.9) or (c.y > -.02 and n.y > .9))
p.finish()

# ---- core: rock tower with cave windows full of lava light
p = Piece("VolcanoCore", budget=900)
p.box((9.5, 9.5, 20), (0, 0, 10), "darkbrown", bevel=0)
win = [(-2.6, 5.2), (-.4, 4.8), (2.7, 5.1), (3.0, 8.6), (2.9, 12.2), (1.5, 14.7), (-.7, 15.2), (-2.5, 13.6), (-3.1, 9.5)]
out = [(-3.5, 3.9), (-.3, 3.5), (3.7, 4.0), (4.2, 8.4), (3.9, 12.9), (2.1, 16.2), (-1.0, 16.6), (-3.6, 14.7), (-4.2, 9.4)]
s = [p.plate(win, .3, (0, -4.72, 0), "lava", glow=True, bevel=0),
     ring(p, out, [(x * .94, 10 + (z - 10) * .95) for x, z in win], -4.6, -5.1, "plum"),
     p.box((.65, .34, 10.4), (.35, -4.88, 9.9), "plum", rot=(0, 5, 0), bevel=0),
     p.box((6.2, .3, .65), (0, -4.87, 10.6), "plum", rot=(0, -6, 0), bevel=0)]
crack = [(-3.4, 20), (-2.7, 20), (-2.2, 18.6), (-.9, 18.3), (.2, 17.1), (-1.2, 17.6), (-2.7, 17.9)]
s.append(p.plate(crack, .2, (0, -4.74, 0), "lava", glow=True, bevel=0))
s.append(p.plate([(3.3, 0), (2.6, 0), (2.2, 1.3), (.6, 1.7), (-.8, 2.9), (.9, 2.4), (2.7, 2.1)], .2, (0, -4.74, 0), "lava", glow=True, bevel=0))
for z, h, w, c in ((3.4, 6.2, 1.9, "brown"), (10.2, 6.6, 1.6, "plum"), (16.7, 5.8, 2.0, "brown")):
    s.append(p.box((w, w, h), (-5.05 + w / 2, -5.05 + w / 2, z), c, bevel=.35, segments=1))
p.spin(4, *s)
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 19.95))
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.74)
p.finish()

# ---- column: four fat boulders with lava squeezed out between them
p = Piece("VolcanoColumn", budget=300)
p.cyl(1.32, 15, (0, 0, 7.5), "lava", glow=True, sides=8, bevel=0)
for k, (w, a, c) in enumerate([(3.35, 7, "plum"), (3.1, -9, "brown"), (3.4, 4, "plum"), (3.05, -14, "brown")]):
    p.box((w, w, 3.2), (0, 0, 1.875 + k * 3.75), c, rot=(0, 0, a), bevel=.45, segments=1, smooth=0)
    for q in (0, 1):
        t = a + 90 * (k + 2 * q); up = 1 if k % 2 else -1
        decal(p, [(-.6, 1.4 * up), (.35, 1.4 * up), (.45, .3 * up), (1.0, -1.0 * up), (-.3, -.1 * up)], .07,
              (math.sin(R(t)) * w / 2, -math.cos(R(t)) * w / 2, 1.875 + k * 3.75), (0, 0, t))
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 14.95))
p.finish()

# ---- truss: crossed giant chains holding a hot boulder
p = Piece("VolcanoTruss", budget=800)
p.cyl(.9, 47.4, (0, 0, .78), "plum", rot=(0, 90, 0), sides=6, bevel=0, smooth=0)
ang = math.atan2(14.0, 23)
for sx in (1, -1):
    for sz in (1, -1):
        a = math.atan2(sz * math.sin(ang), sx * math.cos(ang))
        for k, (d, size) in enumerate(((6.2, 6), (10.6, 0), (15.0, 5), (19.4, 0), (24.2, 5.8))):
            at = (d * math.cos(a), 0, 15.3 + d * math.sin(a))
            if size: p.box((size, 1.4, 1.4), at, "darkgrey", rot=(0, -math.degrees(a), 0), bevel=0)
            else:
                o = p.torus(1.95, .72, at, "steel", rot=(90, 0, 0), sides=8, ring=4, smooth=0)
                for v in o.data.vertices:                                  # stretch the ring into a link
                    x, y = v.co.x, v.co.y
                    x += math.copysign(1.0, x) if abs(x) > .01 else 0
                    v.co.z *= 1.2; v.co.x, v.co.y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
p.plate([(-1.6, -4.1), (1.9, -3.9), (4.2, -1.7), (4.0, 1.8), (1.5, 4.2), (-2.0, 3.9), (-4.3, 1.5), (-3.9, -2.0)], 1.5, (0, 0, 15.3), "brown", bevel=.4, segments=1, smooth=0)
flame = [(-1.3, -2.6), (1.3, -2.6), (2.3, -.9), (1.9, .9), (1.1, .2), (.3, 2.9), (-1.0, .9), (-1.6, 1.4), (-2.3, -.8)]
p.plate(flame, 1.76, (0, 0, 15.3), "lava", glow=True, bevel=0)
p.cull(lambda c, n: abs(n.x) > .9 and abs(c.x) > 23.6)
p.cull(lambda c, n: abs(c.y) < .7 and c.x ** 2 + (c.z - 15.3) ** 2 < 3.6 ** 2)
p.finish()

# ---- A: grumpy volcano that has caught a fever
p = Piece("VolcanoDecorA", budget=1600)
cone = [(3.45, 0), (3.3, 1.2), (2.65, 3.6), (2.0, 6.2), (1.75, 7.7), (1.95, 8.2)]
p.lathe(cone + [(1.75, 8.6), (1.25, 8.4), (1.1, 7.7)], color="brown", sides=12, smooth=45)
p.lathe([(1.3, 8.1), (.95, 8.9), (.75, 9.9), (.85, 10.6), (0, 11.0)], color="lava", glow=True, sides=6, smooth=60)
puffs = ((0, 0, 11.3, 2.6), (1.35, .1, 10.5, 1.7), (-1.4, -.1, 10.7, 1.9), (.4, -.9, 10.4, 1.5), (-.2, .9, 10.6, 1.7))
for x, y, z, d in puffs:
    p.ball(d, (x, y, z), "lava", glow=True, detail=2)
def radius(z):
    for (r0, z0), (r1, z1) in zip(cone, cone[1:]):
        if z <= z1: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return cone[-1][0]
def slope(a, z, lift=0):
    r = radius(z) + lift
    return (r * math.sin(R(a)), -r * math.cos(R(a)), z)
for a, z1 in ((62, 2.6), (118, 4.6), (180, 2.7), (243, 4.0), (300, 3.2)):
    pts = [(1.0 * math.sin(R(a)), -1.0 * math.cos(R(a)), 8.5), slope(a, 8.3, -.1), slope(a + 2, 7.2, -.05), slope(a + 4, (7.4 + z1) / 2, -.1), slope(a + 7, z1 + .4, -.2), slope(a + 7, z1 - .3, -.3)]
    p.tube(pts, [.5, .6, .5, .6, .9, .45], color="lava", glow=True, sides=6, steps=2)
p.eyes(.95, -2.55, 5.3, size=1.55, look=(0, -.35))
for s in (1, -1): p.box((1.9, .7, .55), (s * 1.0, -2.8, 6.2), "darkbrown", rot=(0, -s * 24, 0), bevel=.12, segments=1)
p.tube([(-1.2, -3.0, 2.9), (-.6, -3.15, 3.5), (.6, -3.15, 3.5), (1.2, -3.0, 2.9)], .24, color="darkbrown", sides=5, steps=2, shade=False)
p.tube([(.62, -2.85, 3.42), (2.7, -3.15, 4.7)], .3, color="white", sides=7, steps=1)      # thermometer
p.tube([(.7, -3.14, 3.51), (2.3, -3.32, 4.46)], .14, color="red", sides=5, steps=1, shade=False)
p.ball(.75, (2.75, -3.1, 4.73), "red", detail=1)
p.cull(lambda c, n: buried(c, [(x, y, z, d * .68) for x, y, z, d in puffs]) or n.z < -.9 and c.z < .05)
p.cull(lambda c, n: c.z < 8.1 and math.hypot(c.x, c.y) < radius(c.z) * .96 - .2)
p.hull("cyl", (6.4, 4), (0, 0, 2), color="brown"); p.hull("cyl", (4.4, 4.6), (0, 0, 6.3), color="brown")
p.finish()

# ---- B: lava monster relaxing in a hot tub
p = Piece("VolcanoDecorB", budget=1600)
p.lathe([(3.0, 0), (3.3, 3.1), (2.75, 3.1), (2.7, 2.4)], color="wood", sides=14, smooth=20)
p.lathe([(3.06, .35), (3.24, .35), (3.3, .95), (3.1, .95)], color="darkgrey", sides=14)
p.lathe([(3.2, 2.0), (3.38, 2.0), (3.44, 2.6), (3.2, 2.6)], color="darkgrey", sides=14)
p.lathe([(2.8, 2.75), (0, 2.95)], color="lava", glow=True, sides=14)
for a, L in ((24, 1.5), (47, .8), (200, 1.7), (278, 1.1)):                 # it splashes a little
    x, y = 3.0 * math.sin(R(a)), -3.0 * math.cos(R(a))
    p.tube([(x * .85, y * .85, 2.95), (x * 1.0, y * 1.0, 3.2), (x * 1.06, y * 1.06, 2.7), (x * 1.04, y * 1.04, 2.7 - L)], [.35, .42, .3, .42], color="lava", glow=True, sides=6, steps=1)
p.lathe([(2.0, 2.6), (1.95, 3.8), (1.45, 5.0), (1.65, 5.9), (1.75, 6.9), (1.3, 8.1), (0, 8.6)], (0, .5, 0), "orange", sides=14, smooth=60)
for s, hand in ((1, (2.98, -1.0, 3.35)), (-1, (-2.98, -.7, 3.4))):         # arms on the rim
    p.tube([(s * 1.2, .5, 4.8), (s * 2.5, .6, 4.7), (s * 3.0, 0, 3.85), hand], [.6, .55, .5, .5], color="orange", sides=6, steps=2)
    p.ball((.9, 1.2, .75), hand, "orange", detail=2)
p.ball((1.3, .65, 1.45), (.72, -1.05, 6.7), "white", detail=2, shade=False)
p.ball((.7, .4, .75), (.85, -1.3, 6.55), "black", detail=2, shade=False)
p.box((1.5, .8, .75), (.72, -1.08, 7.2), "darkorange", rot=(0, -6, 0), bevel=.15, segments=1)
p.cyl(.88, .45, (-.8, -1.15, 6.75), "darkgreen", rot=(82, 0, -14), sides=10, bevel=0)   # cucumber slice
p.cyl(.7, .52, (-.8, -1.15, 6.75), "mint", rot=(82, 0, -14), sides=10, bevel=0, shade=False)
p.tube([(-.75, -1.02, 5.75), (0, -1.22, 5.4), (.85, -1.0, 5.9)], .16, color="darkred", sides=5, steps=3, shade=False)
p.torus(1.45, .55, (0, .5, 7.95), "pink", rot=(-6, 0, 0), sides=12, ring=5)               # towel round the head
p.ball((3.5, 3.4, 3.9), (0, .5, 8.55), "blush", detail=2)
p.tube([(.3, -1.25, 8.0), (.7, -.7, 9.6), (.2, .5, 10.3), (-.3, 1.9, 9.5), (-.5, 2.45, 7.9), (-.5, 2.35, 6.8)], [.4, .65, .75, .7, .65, .85], color="pink", sides=6, steps=2)
p.ball((1.25, 1.5, .95), (.2, -1.95, 3.2), "yellow", detail=2)                             # rubber duck
p.ball(.85, (.2, -2.35, 3.95), "yellow", detail=2); p.ball((.5, .5, .22), (.2, -2.8, 3.88), "orange", detail=1, smooth=80)
for s in (1, -1): p.ball(.2, (.2 + s * .22, -2.7, 4.12), "black", detail=1, shade=False)
p.cull(lambda c, n: c.z < .05 and n.z < -.9 or c.z < 2.7 and math.hypot(c.x, c.y) < 2.6)
p.cull(lambda c, n: buried(c, [(0, .5, 8.5, 3.4)]))
p.cull(lambda c, n: buried(c, [(.72, -1.05, 6.7, 1.7)]) and n.y > .3)
p.cull(lambda c, n: 2.9 < c.z < 8.0 and math.hypot(c.x, c.y - .5) < 1.35)
p.hull("cyl", (6.6, 3.2), (0, 0, 1.6), color="wood"); p.hull("cyl", (3.6, 6), (0, .5, 6), color="orange")
p.finish()
