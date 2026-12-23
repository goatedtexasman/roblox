"""Signs and lift parts on the tower: navy boards, gold frames, bulbs, steel and hazard tape."""
import math
import bpy, bmesh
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


# ---- LUCK board: gold frame, four-leaf clovers on the corners, every second bulb lit
p = Piece("LuckBoard", budget=700)
loft(p, [(32.6, 12.6, 1.0, .5), (32.6, 12.6, 1.0, .3)], "navy", shade=False)
frame(p, 33, 13, 30.4, 10.4, -.6, .42, "gold", r=1.0, c=.18)
ring = around(31.75, 11.75, 7, 1)
bulbs(p, ring[::2], .6, -.38, "lemon", tall=.86, sides=8, glow=True)
bulbs(p, ring[1::2], .6, -.38, "green", tall=.86, sides=8)
quarter = [(.16, 0), (.64, .14), (.5, .5), (.14, .64)]                   # heart-shaped leaves on the diagonals
clover = [q for k in range(4) for q in [(x, z) if k == 0 else (-z, x) if k == 1 else (-x, -z) if k == 2 else (z, -x) for x, z in quarter]]
for x in (-15.85, 15.85):
    for z in (-5.85, 5.85): p.plate(clover, .5, (x, -.62, z), "green", bevel=0, shade=False)
p.cull(lambda c, n: n.y > .9 and c.y < .45)
p.hull("box", (33, .8, 13), (0, .1, 0), color="navy", ghost=True)
p.finish()

# ---- the big marquee: red frame, gold lips, a star on every corner
p = Piece("TitleSign", budget=1400)
loft(p, [(47, 15, 1.2, .6), (47, 15, 1.2, .3)], "navy", shade=False)
frame(p, 48, 16, 45.5, 13.5, -.55, .5, "red", r=1.3, c=.25)
frame(p, 45.6, 13.6, 45, 13, -.8, .4, "gold", r=.1, c=.12, n=1)
ring = around(46.8, 14.8, 14, 4)
bulbs(p, ring[::2], .57, -.33, "lemon", tall=1.45, sides=8, glow=True)
bulbs(p, ring[1::2], .57, -.33, "orange", tall=1.45, sides=8)
star = [(q * math.sin(R(36 * k)), q * math.cos(R(36 * k))) for k in range(10) for q in [.98 if k % 2 == 0 else .5]]
for x in (-23.25, 23.25):
    for z in (-7.25, 7.25):
        p.box((1.46, 1.4, 1.46), (x, -.2, z), "gold", bevel=.2, segments=1)
        p.plate([(.7 * a, .7 * b) for a, b in star], .5, (x, -.95, z), "red", bevel=0, shade=False)
p.cull(lambda c, n: n.y > .9 and c.y < .55)
p.hull("box", (48, 1, 16), (0, .1, 0), color="red", ghost=True)
p.finish()

# ---- floor sign on the core: number board with a title bar on top
p = Piece("CoreSign", budget=400)
loft(p, [(10, 6.75, .5, .3, 0, -.225), (10, 6.75, .5, -.3, 0, -.225), (9.8, 6.55, .4, -.38, 0, -.225),
         (9.3, 6.18, 0, -.38), (9.3, 6.18, 0, .3)], "navy", ring=True)
frame(p, 9.34, 6.22, 9, 6, -.48, .25, "gold", r=.02, c=.05, n=1)
loft(p, [(10, 2.7, .4, .28, 0, 4.45), (10, 2.7, .4, -.35, 0, 4.45), (9.84, 2.54, .3, -.45, 0, 4.45),
         (9.6, 2.2, 0, -.45, 0, 4.3), (9.6, 2.2, 0, .28, 0, 4.3)], "gold", ring=True)
bulbs(p, [(x, z) for x in (-4.76, 4.76) for z in (-3.33, 0)], .23, -.33, "gold", tall=.5)
p.cull(lambda c, n: n.y > .9)
p.hull("box", (10, .5, 9.4), (0, 0, 1.1), color="navy", ghost=True)
p.finish()

# ---- lift pad rim: low charcoal ramp, steel corners, glowing arrows
p = Piece("LiftPad", budget=400)
loft(p, [(10.6, 10.6, .5, 0), (10.6, 10.6, .5, .12), (10.1, 10.1, .3, .52), (9, 9, 0, .52), (9, 9, 0, 0)], "charcoal", ring=True, up=True)
arrows = []
for k in range(4):
    def at(x, y, z, k=k):
        for _ in range(k): x, y = -y, x
        return (x, y, z)
    for x in (-1.5, 0, 1.5):         # hazard ticks in the middle of every side
        faces(p, [[at(x - .55, -4.95, .57), at(x + .05, -4.95, .57), at(x + .55, -4.53, .57), at(x - .05, -4.53, .57)]], "yellow")
o = p.plate([(4.85, 5.0), (2.1, 5.0), (2.65, 4.52), (4.52, 4.52), (4.52, 2.65), (5.0, 2.1), (5.0, 4.85)], .3, (0, 0, .45), "cyan", rot=(90, 0, 0), bevel=0, glow=True)
p.spin(4, o)
p.cull(lambda c, n: n.z < -.9)
for s in (-1, 1):
    p.hull("box", (10.6, .8, .5), (0, s * 4.9, .25), color="charcoal", ghost=True); p.hull("box", (.8, 9, .5), (s * 4.9, 0, .25), color="charcoal", ghost=True)
p.finish()

# ---- arch over the lift
p = Piece("LiftGate", budget=1200)
for x in (-7, 7):
    p.box((1.9, 1.9, 13.5), (x, 0, 8), "navy", bevel=.2, segments=1)
    p.box((2.4, 2.4, 2.4), (x, 0, 1.2), "yellow", bevel=.25, segments=1, shade=False)
    p.box((2.3, 2.3, .8), (x, 0, 3.1), "steel", bevel=.2, segments=1)
    p.box((2.4, 2.6, 1.1), (x, 0, 14.1), "gold", bevel=.25, segments=1)
    for k in range(4):                                                   # hazard tape round the feet
        q = []
        for u in (-.75, .15):
            q.append([(u - .15, -1.25, .3), (u + .3, -1.25, .3), (u + .75, -1.25, 2.1), (u + .3, -1.25, 2.1)])
        turn = lambda v: (x + v[0] * math.cos(R(90 * k)) - v[1] * math.sin(R(90 * k)), v[0] * math.sin(R(90 * k)) + v[1] * math.cos(R(90 * k)), v[2])
        faces(p, [[turn(v) for v in f] for f in q], "black")
    for z in (5.2, 7.9, 10.6):                                           # lit arrows running up the posts
        for y in (-.95, .95):
            p.plate([(-.68, 0), (0, .75), (.68, 0), (.68, .8), (0, 1.55), (-.68, .8)], .3, (x, y, z), "lime", bevel=0, glow=True)
loft(p, [(16.8, 4.8, .3, -.55, 0, 17.2), (16.8, 4.8, .3, .55, 0, 17.2)], "navy", shade=False)
loft(p, [(18, 6, 1.1, 1.4, 0, 17.2), (17.4, 5.4, .8, 1.75, 0, 17.2), (16, 4, 0, 1.75, 0, 17.2),
         (16, 4, 0, -1.75, 0, 17.2), (17.4, 5.4, .8, -1.75, 0, 17.2), (18, 6, 1.1, -1.4, 0, 17.2)], "gold", ring=True)
UP = [(-1.35, 0), (1.35, 0), (1.35, 2.6), (3.2, 2.6), (0, 6.2), (-3.2, 2.6), (-1.35, 2.6)]
BIG = [(-1.95, .3), (1.95, .3), (1.95, 2), (4.5, 2), (0, 7.15), (-4.5, 2), (-1.95, 2)]
p.plate(cut(BIG, .35), 1.3, (0, 0, 19.1), "white", bevel=0)
p.plate(cut(UP, .2), 1.9, (0, 0, 19.35), "green", bevel=.12, segments=1)
for x in (-6.4, 6.4):                                                    # cable wheels
    p.cyl(1.35, 1.3, (x, 0, 20.5), "steel", rot=(90, 0, 0), sides=12, bevel=0)
    p.cyl(.5, 1.7, (x, 0, 20.5), "red", rot=(90, 0, 0), sides=8, bevel=0)
p.cull(lambda c, n: n.z < -.9 and c.z < .05)
for x in (-7, 7): p.hull("box", (2.4, 2.4, 14.5), (x, 0, 7.25), color="navy", ghost=True)
p.hull("box", (18, 2.4, 6), (0, 0, 17.2), color="gold", ghost=True)
p.hull("box", (4, 1.8, 5.6), (0, 0, 23), color="green", ghost=True)
p.finish()
