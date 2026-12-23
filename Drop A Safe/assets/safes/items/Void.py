"""Void: an alien relic that locks up a black hole. The corners are torn off the body and hang on the light inside."""
import itertools, math
import bpy, bmesh
from mathutils import Vector
from kit import Safe

i = Safe("Void")
F = -2.25                                      # front face of the body
G1, G2 = "magenta", "cyan"
# the whole body as planes (normal, distance): sides and back bulge out in the middle
BODY = [((0, 0, 1), 2.2), ((0, 0, -1), 2.0), ((0, -1, 0), -F)]
for s in (-1, 1):
    BODY += [((1, 0, 0.16 * s), 2.55), ((-1, 0, 0.16 * s), 2.55), ((0, 1, 0.16 * s), 2.45)]
CUT = 4.85                                     # |x| + |y| + |z| where the corners break off


def cut(planes):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=12)
    for n, d in planes:
        n = Vector(n)
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=n * d / n.length_squared, plane_no=n, clear_outer=True, dist=1e-5)
        e = [x for x in r["geom_cut"] if isinstance(x, bmesh.types.BMEdge)]
        if len(e) > 2: bmesh.ops.contextual_create(bm, geom=e)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def gem(bm, color, edge=None, width=0.1, at=(0, 0, 0), **kw):
    """Flat-sided solid whose bevelled edges have their own colour."""
    layers = [(color, None)]
    if edge:
        flat = [f.normal.copy() for f in bm.faces]
        sharp = [e for e in bm.edges if e.calc_face_angle(0) > math.radians(25)]
        bmesh.ops.bevel(bm, geom=sharp, offset=width, segments=1, affect="EDGES", profile=0.5)
        bm.normal_update()
        trim = {f.index for f in bm.faces if not any(f.normal.dot(n) > 0.999 for n in flat)}
        layers = [(color, False), (edge, True)]
    me = bpy.data.meshes.new("gem"); bm.to_mesh(me); bm.free()
    for c, want in layers:
        part = me.copy()
        if want is not None:
            b = bmesh.new(); b.from_mesh(part); b.faces.ensure_lookup_table()
            bmesh.ops.delete(b, geom=[f for f in b.faces if (f.index in trim) != want], context="FACES")
            b.to_mesh(part); b.free()
        o = bpy.data.objects.new("gem", part); o.location = at
        i.add(o, c, smooth=0, **kw)


CORNERS = list(itertools.product((-1, 1), repeat=3))
gem(cut(BODY + [(c, CUT) for c in CORNERS]), "plum", "darkpurple", 0.09)
for c in CORNERS:
    n = Vector(c)
    gem(cut(BODY + [(-n, -CUT - 0.0)]), "darkpurple", "lavender", 0.09, at=n * 0.2)          # torn-off corner
    # light in the crack: a smaller slab from inside the body to inside the corner
    inner = [(m, d - 0.2) for m, d in BODY]
    gem(cut(inner + [(-n, -CUT + 0.3), (n, CUT + 0.75)]), G1, glow=True)

# portal door
def ring(r0, r1, y0, y1, color, sides=24, **kw):
    b = 0.09
    p = [(r0, y0), (r0, y1 - b), (r0 + b, y1), (r1 - b, y1), (r1, y1 - b), (r1, y0)]
    i.lathe(p, (0, F, 0), color, (90, 0, 0), sides, smooth=30, **kw)

ring(1.42, 1.86, -0.2, 0.5, "purple", 16)
i.cyl(1.55, 0.4, (0, F, 0), "black", rot=(90, 0, 0), sides=16, bevel=0, shade=False)
for k in range(5):                             # accretion swirl
    a0 = math.radians(72 * k)
    out, inn = [], []
    for t in range(6):
        u = t / 5; a = a0 + u * 1.75; r = 1.36 - 0.58 * u; w = 0.03 + 0.2 * math.sin(math.pi * min(u * 1.15, 1)) ** 0.8
        out.append((r * math.cos(a), r * math.sin(a))); inn.append(((r - w) * math.cos(a), (r - w) * math.sin(a)))
    i.plate(out + inn[::-1], 0.3, (0, F - 0.17, 0), G1, bevel=0, glow=True)
i.torus(0.66, 0.085, (0, F - 0.3, 0), G2, (90, 0, 0), sides=18, ring=4, glow=True)
i.ball((1.2, 0.8, 1.2), (0, F - 0.22, 0), "black", detail=2, shade=False)
for k in range(3):                             # claws that hold it shut: the handle
    a = math.radians(120 * k + 90)
    pt = lambda r, da, y: (r * math.cos(a + da), F - y, r * math.sin(a + da))
    i.tube([pt(1.62, 0, 0.3), pt(1.5, 0.03, 0.8), pt(1.02, 0.25, 0.98), pt(0.5, 0.75, 0.74)], [0.26, 0.26, 0.2, 0.02],
           color="lavender", sides=6, steps=2)
    i.ball(0.78, pt(1.62, 0, 0.42), "darkpurple", detail=1, smooth=0)

for z in (-0.62, 0.62):                       # hinges
    i.box((0.9, 0.34, 0.42), (-1.9, F - 0.2, z), "darkpurple", bevel=0.07, segments=1)
    i.cyl(0.25, 0.8, (-2.3, F - 0.2, z), "lavender", sides=10, bevel=0)

# runes, drawn as (across, up) strokes
def rune(place, strokes, r=0.11):
    for s in strokes:
        i.tube([place(u, v) for u, v in s], r, color=G2, sides=4, steps=1, glow=True, smooth=30)

# sides: a slit-pupil eye with three lashes. Back: a spiral falling into a point
SIDE = [[(-0.95, 0), (-0.4, 0.42), (0.4, 0.42), (0.95, 0), (0.4, -0.42), (-0.4, -0.42), (-0.95, 0)], [(0, 0.3), (0, -0.3)],
        [(0, 0.72), (0, 1.02)], [(-0.55, 0.68), (-0.72, 0.9)], [(0.55, 0.68), (0.72, 0.9)], [(-0.3, -0.85), (0.3, -0.85)]]
SPIRAL = [((1.05 - 0.09 * k) * math.cos(0.8 * k + 0.6), (1.05 - 0.09 * k) * math.sin(0.8 * k + 0.6)) for k in range(11)]
for x in (-1, 1):
    i.cyl(1.5, 0.6, (x * 2.42, 0, 0), "darkpurple", rot=(0, 90 * x, 0), top=1.28, sides=8, bevel=0, smooth=0)
    rune(lambda u, v: (x * 2.74, u, v), SIDE)
i.cyl(1.55, 0.6, (0, 2.32, 0), "darkpurple", rot=(-90, 0, 0), top=1.33, sides=8, bevel=0, smooth=0)
B = lambda u, v: (u, 2.64, v)
rune(B, [SPIRAL])

# claw feet
for x in (-1, 1):
    for y in (-1, 1):
        o = i.tube([(x * 1.4, y * 1.35, -1.7), (x * 1.9, y * 1.85, -2.1), (x * 2.35, y * 2.25, -2.35), (x * 2.5, y * 2.4, -3.0)],
                   [0.55, 0.6, 0.45, 0.08], color="lavender", sides=6, steps=1, smooth=0)
        for v in o.data.vertices: v.co.z = max(v.co.z, -2.8)

# top: a small black hole held by four horns
O = (0, 0.05, 2.92)
i.cyl(0.9, 0.36, (0, 0.05, 2.25), "darkpurple", sides=8, top=0.55, bevel=0, smooth=0)
i.lathe([(0.6 * math.sin(math.pi * k / 6), -0.6 * math.cos(math.pi * k / 6)) for k in range(7)], O, "black", sides=12, smooth=80, shade=False)
i.torus(1.08, 0.11, O, G1, (18, -18, 0), sides=22, ring=5, glow=True)
for x in (-1, 1):
    for y in (-1, 1):
        i.tube([(x * 1.84, y * 1.8, 2.2), (x * 2.02, y * 1.96, 2.7), (x * 1.86, y * 1.8, 3.2), (x * 1.4, y * 1.35, 3.54)],
               [0.36, 0.3, 0.2, 0.02], color="lavender", sides=6, steps=2)
i.torus(1.0, 0.1, (0, 0, -2.0), G1, sides=12, ring=4, glow=True)   # underside
i.finish()
