"""DISCO floor and the storey above it: a dance floor, a jukebox tower, a singing speaker and a DJ."""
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


def mirrorball(p, r, at, segs=8, rings=5, colors=("steel", "white", "lavender", "lightgrey", "sky"), turn=0):
    """Faceted ball whose tiles have different colours."""
    bms = [bmesh.new() for _ in colors]
    pt = lambda i, k: (r * math.sin(math.pi * i / rings) * math.cos(2 * math.pi * (k % segs) / segs), r * math.sin(math.pi * i / rings) * math.sin(2 * math.pi * (k % segs) / segs), r * math.cos(math.pi * i / rings))
    for i in range(rings):
        for k in range(segs):
            q = [pt(i, k), pt(i + 1, k), pt(i + 1, k + 1), pt(i, k + 1)]
            if i == 0: q.pop()
            if i == rings - 1: q.pop(1)
            b = bms[(k * 2 + i * 3 + (k * i) % 3) % len(colors)]
            b.faces.new([b.verts.new(v) for v in q])
    for b, c in zip(bms, colors):
        me = p_mesh(b); o = p.add(me, c, smooth=0); o.location = at; o.rotation_euler = (0, 0, R(turn))


def p_mesh(b):
    """Tiles do not touch in the mesh, so normals are set outwards here and not by the kit."""
    import bpy
    b.normal_update()
    for f in b.faces:
        if f.normal.dot(f.calc_center_median()) < 0: f.normal_flip()
    me = bpy.data.meshes.new("tiles"); b.to_mesh(me); b.free()
    return bpy.data.objects.new("tiles", me)


def disc(r, n, turn=0):
    return [(r * math.cos(2 * math.pi * k / n + turn), r * math.sin(2 * math.pi * k / n + turn)) for k in range(n)]


STAR = [(r * math.sin(k * math.pi / 5), r * math.cos(k * math.pi / 5)) for k, r in enumerate([1, .48] * 5)]


# ---- floor: dance floor of coloured tiles, marquee bulbs and small mirror balls under the edge
p = Piece("DiscoSlab", budget=1800)
p.box((27.9, 27.9, 1.6), (13.95, -13.95, -.95), "plum", bevel=0, shade=False)
tiles = ["lavender", "purple", "lavender", "magenta", "purple", "pink", "purple", "lavender",
         "lavender", "purple", "lavender", "purple", "magenta", "lavender", "purple", "pink"]
insets = {1: "cyan", 3: "pink", 5: "lavender", 8: "white", 10: "cyan", 12: "yellow", 14: "magenta", 7: "white", 4: "pink", 6: "lavender", 9: "lavender", 11: "pink"}
for a in range(4):
    for b in range(4):
        k = a * 4 + b; x, y = 3.25 + a * 6.5, -3.25 - b * 6.5
        p.box((6.24, 6.24, .5), (x, y, -.25), tiles[k], bevel=.16, segments=1, shade=False)
        if k in insets: flat(p, [(u * 2.1, v * 2.1) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] if k % 3 else [(u * 2.6, v * 2.6) for u, v in STAR], x, y, insets[k], .05, 0 if k % 3 else 20)
hazard(p)
p.box((28, 28, 1.6), (14, -14, -2.4), "darkpurple", bevel=0)
p.box((28.2, 1.2, 1.7), (14.1, -27.5, -1.75), "indigo", bevel=.25, segments=1); p.box((1.2, 28.2, 1.7), (27.5, -14.1, -1.75), "indigo", bevel=.25, segments=1)
for z in (-.8, -2.75):
    p.box((28.3, 1.2, .5), (14.15, -27.75, z), "magenta", bevel=0); p.box((1.2, 28.3, .5), (27.75, -14.15, z), "magenta", bevel=0)
for k in range(9):
    t = 1.55 + k * 3.1
    p.ball((1.3, .9, 1.2), (t, -28.03, -1.8), "lemon", detail=1, glow=True); p.ball((.9, 1.3, 1.2), (28.03, -t, -1.8), "lemon", detail=1, glow=True)
for side, row in enumerate((((4, 5.2, 1.0), (10.6, 7.6, 1.35), (15.4, 4.6, .85), (22.6, 6.4, 1.15)), ((6.4, 6.6, 1.2), (12.2, 4.6, .85), (18.6, 7.5, 1.3), (24, 5, 1.0)))):
    for t, z, r in row:
        x, y = (t, -27.1) if side == 0 else (27.1, -t)
        p.cyl(.15, z - 2.8, (x, y, -(z + 2.8) / 2), "gold", sides=4, bevel=0); p.cyl(r * .42, .5, (x, y, -z + r + .05), "gold", sides=6, bevel=0)
        mirrorball(p, r, (x, y, -z), 7, 4, ("sky", "white", "pink"), t * 20)
for k in range(4):                                                                             # sunburst seen from below
    a, b = R(4 + k * 22.5), R(15.25 + k * 22.5)
    far = lambda q: 26 / max(math.cos(q), math.sin(q))
    pts = [(far(a) * math.cos(a), -far(a) * math.sin(a)), (far(b) * math.cos(b), -far(b) * math.sin(b)), (4.5 * math.cos(b), -4.5 * math.sin(b)), (4.5 * math.cos(a), -4.5 * math.sin(a))]
    p.plate(pts, .5, (0, 0, -3.2), "pink" if k % 2 else "magenta", rot=(-90, 0, 0), bevel=0, shade=False)
p.cull(lambda c, n: -1.2 < c.z < -.2 and abs(n.z) < .1 and c.x < 25 and c.y > -25)
p.cull(lambda c, n: -2.5 < c.z < -1.1 and (n.y > .25 and c.y < -26.8 or n.x < -.25 and c.x > 26.8))
p.cull(lambda c, n: n.z < -.9 and -1.75 > c.z > -1.8 or n.z < -.9 and c.z > -1.05)
p.cull(lambda c, n: n.z > .9 and c.z < -.7 and c.z > -3.3 and c.x < 25 and c.y > -25)
p.cull(lambda c, n: (c.x < .02 and n.x < -.9) or (c.y > -.02 and n.y > .9))
p.finish()

# ---- core: jukebox tower, an equaliser in every window and a speaker under it
p = Piece("DiscoCore", budget=900)
p.box((9.3, 9.3, 20), (0, 0, 10), "darkpurple", bevel=0)
sides = [p.plate(arch(2.75, 6.8, 15), .2, (0, -4.62, 0), "plum", bevel=0, shade=False),
         ring(p, arch(2.65, 6.8, 15), arch(3.35, 6.1, 15), -5.05, -4.6, "magenta")]
for x, h in ((-2.0, 5), (-1.0, 8.4), (0, 6.2), (1.0, 9), (2.0, 3.6)):
    sides.append(p.box((.72, .3, h), (x, -4.75, 7.2 + h / 2), "cyan", glow=True, bevel=0))
sides.append(p.lathe([(2.45, 0), (2.45, .45), (2.05, .45), (.95, .1), (.8, .4), (0, .5)], (0, -4.6, 3.1), "purple", rot=(90, 0, 0), sides=10, smooth=30))
sides.append(p.cyl(.65, 20, (-4.45, -4.45, 10), "gold", sides=8, bevel=0))
p.spin(4, *sides)
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 19.95))
p.cull(lambda c, n: max(abs(c.x), abs(c.y)) < 4.64)
p.finish()

# ---- column: light tube in a cage
p = Piece("DiscoColumn", budget=300)
p.cyl(1.12, 15, (0, 0, 7.5), "hotpink", sides=8, bevel=0, glow=True)
for x in (-1, 1):
    for y in (-1, 1): p.box((.55, .55, 15), (x * .99, y * .99, 7.5), "indigo", rot=(0, 0, 45), bevel=0)
for z, c in ((0, "gold"), (3.75, "cyan"), (7.5, "gold"), (11.25, "cyan"), (15, "gold")):
    lo, hi = max(z - .75, 0), min(z + .75, 15)
    p.lathe([(1.5, lo), (1.85, lo + .3 if lo else 0), (1.85, hi - .3 if hi < 15 else 15), (1.5, hi)] if 0 < z < 15 else ([(1.85, 0), (1.85, .5), (1.4, .8)] if z == 0 else [(1.4, 14.2), (1.85, 14.5), (1.85, 15)]), color=c, sides=8, smooth=0)
p.cull(lambda c, n: abs(n.z) > .95 and (c.z < .05 or c.z > 14.95))
p.cull(lambda c, n: 1.05 < math.hypot(c.x, c.y) < 1.3 and abs(n.z) < .1 and c.x * n.x + c.y * n.y < 0)
p.finish()

# ---- truss: stage lights on crossed rails, a giant record in the middle
p = Piece("DiscoTruss", budget=800)
for z in (.4, 3): p.box((47.4, .8, .8), (0, 0, z), "lavender", bevel=0)
for k in range(10):
    x = -20.7 + k * 4.6
    p.box((5, .5, .6), (x, 0, 1.7), "purple", rot=(0, 30 if k % 2 else -30, 0), bevel=0)
ang = math.degrees(math.atan2(24.6, 45)); L = math.hypot(45, 24.6); C = (0, 0, 16.3)
for s, y in ((1, -.12), (-1, .12)):
    u = (math.cos(R(ang)), s * math.sin(R(ang)))
    for d in (-1.05, 1.05): p.box((L, 1.1, 1.05), (-u[1] * d, y, C[2] + u[0] * d), "lavender", rot=(0, -s * ang, 0), bevel=0)
    for k in (-3, -2, -1, 1, 2, 3):
        p.box((.8, .8, 2.1), (u[0] * k * 7.4, y, C[2] + u[1] * k * 7.4), "purple", rot=(0, -s * ang + 25, 0), bevel=0)
p.cyl(4, 1.5, C, "black", rot=(90, 0, 0), sides=16, bevel=0, shade=False)
p.cyl(3.1, 1.6, C, "darkgrey", rot=(90, 0, 0), sides=14, bevel=0, shade=False)
p.cyl(1.9, 1.7, C, "magenta", rot=(90, 0, 0), sides=12, bevel=0, shade=False); p.cyl(.4, 1.8, C, "yellow", rot=(90, 0, 0), sides=6, bevel=0)
for x, z, t in ((-17.5, 24.7, 26), (-10, 20.6, 14), (10, 20.6, -14), (17.5, 24.7, -26)):
    n = len(p.pieces)
    p.cyl(.88, 2.8, (0, 0, -2.2), "magenta", top=.6, sides=8, bevel=0); p.cyl(.74, .3, (0, 0, -3.6), "yellow", sides=8, bevel=0, glow=True)
    p.box((.4, .5, 1.6), (0, 0, -.4), "indigo", bevel=0)
    move(p, n, (x, 0, z), (0, t, 0))
p.finish()

# ---- A: speaker stack that sings along
p = Piece("DiscoDecorA", budget=1600)
def speaker(r, at, rim, cone, sides=14, d=.45): return p.lathe([(r, 0), (r, d), (r * .8, d), (r * .42, .06), (0, .06)], at, cone if rim is None else rim, rot=(90, 0, 0), sides=sides, smooth=30)
p.box((4.7, 3.3, 4.8), (0, 0, 4.1), "purple", bevel=.35, segments=1)
p.box((3.6, .5, .4), (0, -1.55, 2.05), "yellow", bevel=0)
speaker(2.0, (0, -1.6, 4.3), "yellow", None)
p.cyl(1.62, .2, (0, -1.85, 4.3), "black", rot=(90, 0, 0), sides=14, bevel=0, shade=False)
p.ball((1.9, .6, 1.2), (0, -1.95, 3.55), "hotpink", detail=2)
p.box((1.7, .35, .55), (0, -2.0, 5.42), "white", bevel=0, shade=False)
n = len(p.pieces)
p.box((4.2, 3.0, 3.4), (0, 0, 1.6), "magenta", bevel=.35, segments=1)
for s in (-1, 1): speaker(1.0, (s * 1.0, -1.45, 1.75), "yellow", None, 12, .35)
p.eyes(1.0, -1.85, 1.75, size=1.45, look=(.3, .3))
for s in (-1, 1): p.box((1.25, .5, .38), (s * .98, -1.6, 2.92), "plum", rot=(0, s * 14, 0), bevel=0)
move(p, n, (0, 0, 6.3), (0, 6, 0))
n = len(p.pieces)
p.box((2.4, 2.1, 1.9), (0, 0, .9), "cyan", bevel=.25, segments=1); speaker(.75, (0, -1.0, .9), "indigo", None, 10, .3)
move(p, n, (.0, .1, 9.5), (0, -11, 0))
for x, t in ((-1.25, -8), (1.35, 10)):
    p.box((1.0, 1.1, 1.4), (x, .1, 1.3), "plum", bevel=0)
    p.box((1.7, 2.7, .9), (x * 1.05, -.5, .85), "hotpink", rot=(0, 0, t), bevel=.25, segments=1); p.box((1.8, 2.8, .5), (x * 1.05, -.5, .25), "white", rot=(0, 0, t), bevel=0)
p.tube([(-2.1, 0, 5), (-2.95, -.1, 5.4), (-2.95, -.2, 7.2), (-2.8, -.3, 8.6)], .36, color="plum", sides=6, steps=2)
p.ball((1.15, 1, 1.3), (-2.85, -.3, 9.1), "white", detail=2); 
for a, b in ((-3.2, -3.3), (-2.5, -2.3)): p.tube([(a, -.3, 9.4), (b, -.3, 10.5)], .2, color="white", sides=5, steps=1)
p.tube([(2.1, 0, 4.6), (3.05, -.4, 4.0), (3.0, -1.5, 3.1), (2.6, -2.2, 3.0)], .36, color="plum", sides=6, steps=2)
p.ball((1, 1.1, 1.1), (2.4, -2.4, 3.0), "white", detail=2)
p.cyl(.24, 1.6, (2.2, -2.55, 3.4), "charcoal", rot=(8, -35, 0), top=.36, sides=6, bevel=0); p.ball(.95, (1.7, -2.65, 4.15), "steel", detail=1)
p.hull("box", (4.7, 3.3, 6.5), (0, 0, 3.25), color="purple"); p.hull("box", (4.2, 3, 3.6), (0, 0, 8), color="magenta")
p.finish()

# ---- B: the DJ is a mirror ball
p = Piece("DiscoDecorB", budget=1600)
p.box((6.4, 2.6, 3.9), (0, -1.6, 1.95), "indigo", bevel=.3, segments=1)
p.box((6.9, 3.1, .6), (0, -1.6, 4.05), "magenta", bevel=.2, segments=1); p.box((6.7, 2.9, .5), (0, -1.6, .25), "magenta", bevel=0)
for k, h in enumerate((1, 2, 1.4, 2.5, 1.8, 2.3, .9)): p.box((.6, .4, h), (-2.55 + k * .85, -2.85, .8 + h / 2), "cyan", glow=True, bevel=0)
for s in (-1, 1):
    p.cyl(1.3, .25, (s * 1.9, -1.6, 4.45), "black", sides=14, bevel=0, shade=False); p.cyl(.5, .3, (s * 1.9, -1.6, 4.5), "yellow", sides=8, bevel=0)
p.box((.7, 1.6, .3), (0, -1.6, 4.45), "lavender", bevel=0); p.ball(.45, (0, -1.9, 4.65), "red", detail=1)
p.lathe([(1.2, 0), (1.3, 3), (1.6, 5.6), (1.0, 6.7), (.5, 7)], (0, .9, 0), "hotpink", sides=10, smooth=60)
p.cyl(.55, .3, (0, -.72, 5.55), "gold", rot=(80, 0, 0), sides=8, bevel=0); p.tube([(-.95, -.15, 6.5), (0, -.7, 5.75), (.95, -.15, 6.5)], .13, color="gold", sides=4, steps=1)
mirrorball(p, 2.05, (0, .7, 8.7), 14, 9)
for s in (-1, 1): p.plate([(s * .08, .5), (s * 1.6, .62), (s * 1.45, -.35), (s * .9, -.6), (s * .3, -.4)], .35, (0, -1.35, 8.95), "black", bevel=.06, segments=1, shade=False)
p.box((.8, .3, .28), (0, -1.3, 9.3), "black", bevel=0, shade=False)
p.tube([(-.8, -1.12, 7.85), (0, -1.2, 7.5), (.8, -1.12, 7.85)], .2, color="darkred", sides=5, steps=2, shade=False)
p.tube([(2.15 * math.cos(R(a)), .7, 8.8 + 2.3 * math.sin(R(a))) for a in range(0, 181, 30)], .3, color="yellow", sides=6, steps=1)
for s in (-1, 1): p.cyl(1.0, .8, (s * 2.15, .7, 8.7), "hotpink", rot=(0, 90, 0), sides=10, bevel=.2, segments=1)
p.tube([(-1.3, .8, 5.9), (-2.4, .5, 6.3), (-2.95, .2, 8), (-2.95, 0, 9.8)], [.6, .55, .5, .5], color="hotpink", sides=7, steps=2)
p.ball((1.2, 1, 1.3), (-2.9, 0, 10.4), "white", detail=2); p.tube([(-2.95, 0, 10.7), (-3.05, -.05, 12.2)], .3, color="white", sides=6, steps=1)
p.tube([(1.3, .8, 5.9), (2.5, .3, 5.9), (2.6, -.7, 5.1), (2.2, -1.3, 4.9)], [.6, .55, .5, .45], color="hotpink", sides=7, steps=2)
p.ball((1.1, 1.2, .8), (2.1, -1.5, 4.85), "white", detail=2)
p.cull(lambda c, n: n.z < -.9 and c.z < .1)
p.hull("box", (6.8, 3, 4.3), (0, -1.6, 2.15), color="indigo"); p.hull("cyl", (3, 7), (0, .9, 3.5), color="hotpink"); p.hull("ball", 4.1, (0, .7, 8.7), color="lightgrey")
p.finish()
