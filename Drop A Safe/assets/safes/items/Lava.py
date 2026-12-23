"""Lava: forged in a volcano. Real chunks of rock (a box cracked into 3D cells) around a glowing core,
an iron furnace door, claw feet and a crater that spills over."""
import math, random
import bmesh
from mathutils import Vector
from kit import Safe

i = Safe("Lava")
R = random.Random(11)
CY = 0.15                                      # the body sits a little back, the door needs the room
LO, HI, TOP = -2.35, 2.2, 0.88                 # body bottom, body top, how much narrower the top is


def block(inset=0):
    """The body as a tapered block, as a bmesh."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = 1 if v.co.z < 0 else TOP
        v.co = Vector((v.co.x * (5.1 - 2 * inset) * k, v.co.y * (4.8 - 2 * inset) * k + CY,
                       LO + inset if v.co.z < 0 else HI - inset))
    return bm


# rock shell: one seed per chunk, each chunk is the block cut halfway to every other seed
GAP = 0.32
seeds = {}
for x in (-1, 0, 1):
    for y in (-1, 0, 1):
        for z in (-1, 0, 1):
            j = lambda: R.uniform(-0.42, 0.42) if (x, y, z) != (0, 0, 0) else 0
            seeds[x, y, z] = Vector((x * 1.65 + j(), y * 1.6 + CY + j(), z * 1.5 - 0.05 + j()))
for key in ((-1, 0, 1), (1, 0, -1), (0, 1, 1), (1, 1, 0), (0, -1, 0)):   # fewer, so some chunks are big
    del seeds[key]
for n, (key, s) in enumerate(seeds.items()):
    if key == (0, 0, 0): continue
    bm = block()
    for other in seeds.values():
        if other is s: continue
        d = (other - s).normalized()
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                                     plane_co=(s + other) / 2 - d * GAP / 2, plane_no=d, clear_outer=True)
        edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
        if len(edges) > 2: bmesh.ops.contextual_create(bm, geom=edges)
    push = Vector((key[0], key[1] if key[1] > 0 else 0, 0)) * R.uniform(0, 0.13)
    # sides nobody can see: deep inside the core, or behind the door frame
    deep = lambda c: abs(c.x) < 1.95 and abs(c.y - CY) < 1.75 and -1.95 < c.z < 1.8
    door = lambda c: abs(c.x) < 1.9 and c.y < -1.9 and -1.95 < c.z < 1.75
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(deep(v.co) for v in f.verts) or all(door(v.co) for v in f.verts)], context="FACES")
    inside = lambda c: abs(c.x) < 2.1 and abs(c.y - CY) < 2.0 and -2.1 < c.z < 1.95
    rim = [e for e in bm.edges if len(e.link_faces) == 2 and not any(inside(v.co) for v in e.verts)
           and e.calc_face_angle() > 0.5]            # only the edges you can see get rounded
    bmesh.ops.bevel(bm, geom=rim, offset=0.13, segments=1, affect="EDGES", clamp_overlap=True)
    for v in bm.verts: v.co += push
    me = i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="black" if n % 3 else "charcoal", smooth=0).data
    # the kit guesses which way is out, and can guess wrong on a chunk with a missing side
    if sum(p.area * p.normal.dot(p.center - s - push) for p in me.polygons) < 0: me.flip_normals()
i._mesh(block(0.2), (0, 0, 0), (0, 0, 0), (1, 1, 1), color="lava", glow=True)


# furnace door: frame, light leaking round the edge, slab, barred window, wheel
def octagon(w, lo, hi, c):
    return [(-w + c, lo), (w - c, lo), (w, lo + c), (w, hi - c), (w - c, hi), (-w + c, hi), (-w, hi - c), (-w, lo + c)]


i.plate(octagon(2.05, -2.05, 1.95, 0.75), 0.8, (0, -2.2, 0), "darkred", bevel=0.14, segments=1)
i.plate(octagon(1.68, -1.68, 1.58, 0.6), 0.5, (0, -2.4, 0), "lava", glow=True, bevel=0)
i.plate(octagon(1.5, -1.5, 1.4, 0.53), 0.55, (0, -2.62, 0), "darkgrey", bevel=0.13, segments=1)
for x in (-1, 1):                              # bolts on the frame
    for x2, z in ((1.0, 1.77), (1.0, -1.87), (1.87, 0.85), (1.87, -0.95)):
        i.ball(0.3, (x * x2, -2.6, z), "grey", detail=1)
i.box((2.0, 0.3, 0.72), (0.0, -2.8, 0.86), "charcoal", bevel=0.08, segments=1)
i.box((1.7, 0.3, 0.44), (0.0, -2.84, 0.86), "amber", glow=True, bevel=0)
for x in (-0.51, -0.17, 0.17, 0.51):
    i.box((0.15, 0.2, 0.62), (x, -2.98, 0.86), "charcoal", bevel=0)
for z in (-0.95, 0.1):                         # hinges
    i.cyl(0.27, 0.72, (-1.72, -2.78, z), "grey", sides=9, bevel=0)
    i.box((0.9, 0.25, 0.4), (-1.25, -2.86, z), "grey", bevel=0.07, segments=1)
W = (0.2, -3.17, -0.45)
i.cyl(0.24, 0.5, (W[0], -2.98, W[2]), "charcoal", rot=(90, 0, 0), sides=8, bevel=0)
for k in range(3):                             # three thick arms, like a claw
    a = math.radians(120 * k + 70); c, s = math.cos(a), math.sin(a)
    at = lambda r, y=0: (W[0] + r * c, W[1] + y, W[2] + r * s)
    i.cyl(0.24, 0.85, at(0.45), "red", rot=(0, 90 - math.degrees(a), 0), top=0.16, sides=8, bevel=0)
    i.ball(0.5, at(0.95), "red", detail=1, smooth=80)
i.cyl(0.4, 0.42, W, "red", rot=(90, 0, 0), sides=12, bevel=0)
i.ball((0.52, 0.3, 0.52), (W[0], W[1] - 0.17, W[2]), "amber", detail=2, glow=True)

# claw feet
for x in (-1, 1):
    for y in (-1, 1):
        fx, fy = x * 1.95, CY + y * 1.75
        i.box((1.3, 1.3, 0.75), (fx, fy, -2.42), "charcoal", rot=(0, 0, 8 * x * y), bevel=0.16, segments=1, taper=0.8, smooth=0)
        for t in (-38, 0, 38):
            a = math.atan2(y, x) + math.radians(t)
            c, s = math.cos(a), math.sin(a)
            i.cyl(0.29, 0.75, (fx + 0.7 * c, fy + 0.7 * s, -2.46), "darkred", rot=(0, 108, math.degrees(a)), top=0.09, sides=6, bevel=0, smooth=0)

# crater
S = 11
prof = [(1.95, 1.9), (1.6, 2.35), (1.2, 3.0), (1.1, 3.3), (0.86, 3.25), (0.75, 2.7)]
bm = bmesh.new(); rings = []
for n, (r, z) in enumerate(prof):
    rings.append([])
    for k in range(S):
        a = 2 * math.pi * (k + 0.5 * (n % 2)) / S
        q = r + (R.uniform(-0.12, 0.12) if n < 4 else 0)
        zz = z + (R.uniform(-0.12, 0.2) if n in (3, 4) else 0)
        rings[-1].append(bm.verts.new((q * math.cos(a), CY + q * math.sin(a), zz)))
for a, b in zip(rings, rings[1:]):
    for k in range(S): bm.faces.new((a[k], a[(k + 1) % S], b[(k + 1) % S], b[k]))
bm.faces.new(rings[0]); bm.faces.new(rings[-1])
i._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color="charcoal", smooth=0)
i.cyl(0.98, 0.5, (0, CY, 2.97), "lava", glow=True, sides=11, bevel=0)
for x, y, d in ((-0.25, 0.1, 0.6), (0.32, -0.2, 0.42), (0.2, 0.4, 0.3)):
    i.ball((d, d, d * 0.8), (x, CY + y, 3.24), "amber", glow=True, detail=1, smooth=80)


# lava spilling over the rim and down the body: flat ribbons that hug the rock
def flow(turn, off, wall, down, w=0.36):
    """turn: 0 = right side, 90 = back... off = sideways, wall = distance to that wall, down = how far it runs."""
    P = [(0.7, 3.12, 0.8), (1.05, 3.33, 0.85), (1.32, 2.86, 0.8), (1.68, 2.28, 0.95), (wall - 0.25, 2.2, 1.15), (wall + 0.06, 2.06, 1.05),
         (wall + 0.13, 1.95 - 0.2 * down, 0.8), (wall + 0.16, 1.95 - 0.7 * down, 0.75), (wall + 0.2, 1.95 - 0.87 * down, 1.05), (wall + 0.17, 1.95 - down, 0.55)]
    bm = bmesh.new(); rings = []
    for n, (d, z, k) in enumerate(P):
        a, b = P[max(n - 1, 0)], P[min(n + 1, len(P) - 1)]
        t = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized(); up = Vector((-t.z, 0, t.x))
        o = off * min(1, 0.35 + 0.2 * n)
        rings.append([bm.verts.new(Vector((d, o + e * w * k, z)) + up * h)
                      for e, h in ((-1, -0.2), (-0.95, 0.03), (-0.5, 0.15), (0.5, 0.15), (0.95, 0.03), (1, -0.2))])
    for a, b in zip(rings, rings[1:]):
        for k in range(5): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))   # open underneath
    bm.faces.new(rings[-1])
    i._mesh(bm, (0, CY, 0), (0, 0, turn), (1, 1, 1), color="lava", glow=True, smooth=80)


flow(-90, 0.8, 2.72, 0.42)                     # onto the door frame
flow(180, -0.5, 2.25, 2.0, 0.42)
flow(0, 0.4, 2.25, 1.3)
flow(90, -0.3, 2.12, 2.4, 0.44)
i.finish()
