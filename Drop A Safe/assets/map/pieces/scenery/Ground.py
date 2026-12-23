"""The plaza (a bullseye of paving stones, 14 wedges) and the paths to the bases."""
import math, random
import bpy, bmesh
from kit import Piece

STEP = 2 * math.pi / 14
GAP, SLOPE, DEEP = .2, .2, .12          # half a groove's floor, width of the slanted edge, depth


def make(p, faces, color, up=True):
    """Mesh from lists of corner points. Faces that look down are turned over."""
    bm = bmesh.new(); seen = {}
    for f in faces:
        vs = []
        for c in f:
            key = tuple(round(x, 4) for x in c)
            if key not in seen: seen[key] = bm.verts.new(c)
            if seen[key] not in vs: vs.append(seen[key])
        if len(vs) < 3: continue
        face = bm.faces.new(vs); face.normal_update()
        if up and face.normal.z < -1e-6: face.normal_flip()
    me = bpy.data.meshes.new("stones"); bm.to_mesh(me); bm.free()
    return p.add(bpy.data.objects.new("stones", me), color, smooth=0, shade=False)


def pol(r, a, z):
    """a = angle from -Y, counted counterclockwise."""
    return (r * math.sin(a), -r * math.cos(a), z)


def slab(outline, inner, z):
    """A stone: flat top `inner`, slanted sides down to `outline`."""
    n = len(outline)
    top = [(x, y, z) for x, y in inner]; low = [(x, y, z - DEEP) for x, y in outline]
    return [top] + [[low[i], low[(i + 1) % n], top[(i + 1) % n], top[i]] for i in range(n)]


def sector(r0, r1, a0, a1, z, segs):
    """Ring sector with grooves of even width all round."""
    def loop(d):
        pts = []
        for r, back in ((r0 + d, False), (r1 - d, True)):
            s = math.asin(d / r); arc = [a0 + s + (a1 - a0 - 2 * s) * k / segs for k in range(segs + 1)]
            pts += [pol(r, a, 0)[:2] for a in (reversed(arc) if back else arc)]
        return pts
    return slab(loop(GAP), loop(GAP + SLOPE), z)


def broken(r0, r1, a0, a1, z, seed, smashed=False):
    """The same stone in three pieces, split by a zigzag crack, or smashed to a star of shards by a safe."""
    rnd = random.Random(seed); g, s = GAP * .8, GAP + SLOPE * .8
    if seed % 2: a0, a1 = a1, a0            # crack the other way round
    am, w, rm = (a0 + a1) / 2, (a1 - a0), (r0 + r1) / 2
    hub = (rm + rnd.uniform(-.8, .8), am + rnd.uniform(-.1, .1) * w)
    top, bot = (r1, am + rnd.uniform(.1, .25) * w), (r0, am - rnd.uniform(.05, .2) * w)
    side = (rm + rnd.uniform(-1.5, 1.5), a1)
    out = []
    def poly(corners):
        # shrink each side of the polygon evenly
        pts = [pol(r, a, 0)[:2] for r, a in corners]; n = len(pts)
        area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
        if area < 0: pts.reverse()
        def inset(ds):
            res = []
            for i in range(n):
                a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
                def nrm(p, q):
                    L = math.hypot(q[0] - p[0], q[1] - p[1]); return (-(q[1] - p[1]) / L, (q[0] - p[0]) / L)
                n1, n2 = nrm(a, b), nrm(b, c); k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
                res.append((b[0] + (n1[0] + n2[0]) * ds / k, b[1] + (n1[1] + n2[1]) * ds / k))
            return res
        out.extend(slab(inset(g), inset(s), z))
    if smashed:
        rim = [(r0, a0), (r0, a0 + .55 * w), (r0, a1), (r0 + .6 * (r1 - r0), a1), (r1, a1), (r1, a0 + .4 * w), (r1, a0), (r0 + .4 * (r1 - r0), a0)]
        for k in (0, 2, 4, 6): poly([rim[k], rim[k + 1], hub, rim[k - 1]])
        return out
    poly([(r0, a0), bot, hub, top, (r1, a0)])
    poly([top, hub, side, (r1, a1)])
    poly([bot, (r0, a1), side, hub])
    return out


# ---- the wedge. Rows of stones: inner and outer radius, stones per wedge, height, colours, joint colour
ROWS = [(6, 14, 1, .66, "red"), (14, 23.5, 1, .66, "red"), (23.5, 33.5, 2, .66, "red"), (33.5, 44, 2, .66, "red"),
        (44, 55, 3, .6, "white"), (55, 66, 3, .6, "white"),
        (66, 78, 4, .5, "red"), (78, 90, 4, .5, "red"),
        (90, 101, 4, .4, "cream"), (101, 112.5, 5, .4, "cream"), (112.5, 124, 5, .4, "cream"), (124, 135, 6, .4, "cream"),
        (135, 138, 7, .3, "steel")]
ODD = {(2, 1): "coral", (4, 1): "lightgrey", (5, 2): "lightgrey", (6, 2): "coral", (7, 0): "coral",
       (8, 1): "palegold", (9, 0): "tan", (9, 3): "palegold", (10, 2): "palegold", (11, 1): "palegold", (11, 4): "tan",
       (12, 0): "white", (12, 2): "white", (12, 4): "white"}
CRACKED = {(3, 1): 0, (5, 0): 1, (7, 2): 0, (8, 3): 0, (9, 1): 1, (11, 3): 0}     # 1 = smashed
COIN = (10, 0)
p = Piece("PlazaWedge", budget=1500)
piles = {}
for k, (r0, r1, n, z, color) in enumerate(ROWS):
    w = STEP / n; shift = -STEP / 2 + (w / 2 if k % 2 else 0)       # every other row is shifted half a stone
    for i in range(n):
        a0 = shift + i * w; a1 = a0 + w
        c = ODD.get((k, i), color)
        if (k, i) == COIN:                  # a round golden stone with a star
            x, y, _ = pol((r0 + r1) / 2, (a0 + a1) / 2, 0); turn = (a0 + a1) / 2
            ring = lambda R, n=14, t=0: [(x + R * math.cos(t + 2 * math.pi * j / n), y + R * math.sin(t + 2 * math.pi * j / n)) for j in range(n)]
            piles.setdefault("gold", []).extend(slab(ring(5.05), ring(4.75), z))
            star = [ring(3.6 if j % 2 == 0 else 1.7, 10, turn + math.pi / 2)[j] for j in range(10)]
            make(p, [[(*star[j - 1], z + .05), (*star[j], z + .05), (*star[(j + 1) % 10], z + .05)] for j in range(0, 10, 2)]
                    + [[(*star[j], z + .05) for j in range(1, 10, 2)]], "red")
            continue
        if (k, i) in CRACKED: f = broken(r0, r1, a0, a1, z, k * 10 + i, CRACKED[k, i])
        else: f = sector(r0, r1, a0, a1, z, max(1, round(math.degrees(w) / 4.4)))
        piles.setdefault(c, []).extend(f)
for c, f in piles.items(): make(p, f, c)
# joints: one flat sheet per ring, a step down where the next ring starts, the rim down to the grass
SEG = 6; ang = [-STEP / 2 + STEP * i / SEG for i in range(SEG + 1)]
RINGS = [(6, 44, .66, "darkred"), (44, 66, .6, "moonshade"), (66, 90, .5, "darkred"), (90, 135, .4, "bread"), (135, 138, .3, "storm")]
for i, (r0, r1, z, c) in enumerate(RINGS):
    z -= DEEP; low = RINGS[i + 1][2] - DEEP if i < 4 else -.1
    f = [[pol(r0, a, z), pol(r0, b, z), pol(r1, b, z), pol(r1, a, z)] for a, b in zip(ang, ang[1:])]
    f += [[pol(r1, a, low), pol(r1, b, low), pol(r1, b, z), pol(r1, a, z)] for a, b in zip(ang, ang[1:])]
    make(p, f, c)
make(p, [[(0, 0, .66)] + [pol(6, a, .66) for a in ang]], "yellow")
p.finish()

# ---- path: sand stones in a wonky bond between two fat kerbs
p = Piece("Path", budget=500)
rnd = random.Random(4); piles = {}
def rect(x0, x1, y0, y1, z, d=(GAP, GAP + SLOPE)):
    return slab(*[[(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)] for e in d], z)
rows = 6; h = 34.5 / rows
for k in range(rows):
    y = -17.25 + k * h
    cuts = [-5.7, -1.9, 1.9, 5.7] if k % 2 else [-5.7, 0, 5.7]
    cuts = [c + (rnd.uniform(-.5, .5) if abs(c) < 5 else 0) for c in cuts]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        c = {(0, 1): "tan", (1, 0): "palegold", (2, 0): "palegold", (3, 2): "tan", (4, 0): "tan", (5, 1): "palegold"}.get((k, i), "cream")
        piles.setdefault(c, []).extend(rect(a, b, y, y + h, .35))
for c, f in piles.items(): make(p, f, c)
make(p, [[(-5.8, -17.25, .23), (5.8, -17.25, .23), (5.8, 17.25, .23), (-5.8, 17.25, .23)]], "bread")
for s in (-1, 1):
    for k in range(6):
        y = -17.25 + (k + .5) * 5.75
        p.box((1.4, 5.65, .75), (s * 6.3, y, .125), "white" if k % 2 else "steel", bevel=.2, segments=1, shade=False)
    p.box((1, 34.4, .5), (s * 6.3, 0, .05), "storm", bevel=0, shade=False)
p.cull(lambda c, n: n.z < -.5 or (n.z < .1 and abs(n.y) > .9 and abs(c.y) < 17))
p.finish()
