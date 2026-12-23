"""Clouds, hills and the mountains on the horizon."""
import math, random
import bpy, bmesh
from mathutils import Vector
from kit import Piece


def make(p, bm, color, smooth=180, shade=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("piece"); bm.to_mesh(me); bm.free()
    return p.add(bpy.data.objects.new("piece", me), color, smooth=smooth, shade=shade)


def cloud(p, puffs, floor):
    """Balls (x, y, z, width, depth, height) melted into one cloud: faces inside a neighbour go, the bottom is squashed flat."""
    for i, (x, y, z, w, d, h) in enumerate(puffs):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)
        a = i * 1.3
        for v in bm.verts:
            c = v.co.copy()
            c.x, c.y = c.x * math.cos(a) - c.y * math.sin(a), c.x * math.sin(a) + c.y * math.cos(a)
            v.co = (x + c.x * w, y + c.y * d, z + c.z * h)
            if v.co.z < floor: v.co.z = floor + (v.co.z - floor) * .12
        inside = lambda v: any(j != i and ((v.co.x - q[0]) / q[3]) ** 2 + ((v.co.y - q[1]) / q[4]) ** 2 + ((v.co.z - q[2]) / q[5]) ** 2 < .21
                               and v.co.z > floor + .8 for j, q in enumerate(puffs))
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(inside(v) for v in f.verts)], context="FACES")
        make(p, bm, "white")
        p.hull("ball", (w + d + h) / 3, (x, y, z), color="white", ghost=True)


p = Piece("CloudA", budget=500)
cloud(p, [(1, 0, 2, 38, 35, 32), (-18, 2, -3, 31, 29, 24), (20, -1, -4, 30, 30, 21), (-32, -2, -7, 19, 20, 15), (33.5, 1, -8, 16, 18, 13),
          (13, -6, 5, 23, 21, 19), (-9, -8, -4, 21, 20, 18)], -12)
p.finish()

p = Piece("CloudB", budget=500)         # from the right side it looks a lot like a rubber duck
cloud(p, [(4, 0, -5, 52, 34, 19), (-20, 0, 5, 25, 24, 22), (-34.5, 0, 2.5, 13, 14, 7), (22, 1, -2, 28, 27, 18), (34, 0, 4, 13, 14, 15), (6, -2, 0, 24, 26, 16)], -11)
p.finish()


def dome(R, rows, wobble=None, bump=0):
    """rows: [(height angle in degrees, count), ...] from the foot to the top; the last is one point."""
    bm = bmesh.new(); rings = []
    for k, (e, n) in enumerate(rows):
        e = math.radians(e)
        if n == 1: rings.append([bm.verts.new((0, 0, R))]); continue
        ring = []
        for i in range(n):
            a = 2 * math.pi * (i + .5 * (k % 2)) / n; b = e + (wobble(k, a) if wobble else 0)
            q = R * (1 + bump * math.sin(3 * a + k * .8) * math.cos(b))
            ring.append(bm.verts.new((q * math.cos(a) * math.cos(b), q * math.sin(a) * math.cos(b), q * math.sin(b))))
        rings.append(ring)
    bands = []
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        n, band = len(a), []
        for i in range(n):
            j = (i + 1) % n
            if len(b) == 1: band.append(bm.faces.new((a[i], a[j], b[0]))); continue
            # every other ring is turned half a step: triangles both ways
            if k % 2 == 0: band += [bm.faces.new((a[i], a[j], b[i])), bm.faces.new((a[j], b[j], b[i]))]
            else: band += [bm.faces.new((a[i], a[j], b[j])), bm.faces.new((a[i], b[j], b[i]))]
        bands.append(band)
    return bm, bands


# ---- hill: soft grass with thick patches of darker turf
p = Piece("Hill", budget=500)
bm, _ = dome(50, [(0, 18), (19, 18), (36, 18), (53, 18), (71, 18), (90, 1)])
make(p, bm, "lettuce", smooth=180)
rnd = random.Random(3)
def turf(az, el, r, color, n=12, sx=1.0):
    """A blob of turf lying on the ball, r studs in radius."""
    a, e = math.radians(az), math.radians(el)
    up = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    side = Vector((-math.sin(a), math.cos(a), 0)); fwd = up.cross(side)
    bm = bmesh.new(); q = rnd.uniform(0, 6); jag = [1 + .2 * math.sin(3 * 2 * math.pi * i / n + q) for i in range(n)]
    def ring(k, R): return [bm.verts.new((up * 50 + (side * math.cos(t) * sx + fwd * math.sin(t)) * r * k * jag[i]).normalized() * R)
                            for i, t in enumerate(2 * math.pi * i / n for i in range(n))]
    c, top, low = bm.verts.new(up * 51.1), ring(.8, 50.9), ring(1, 49)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((c, top[i], top[j])); bm.faces.new((top[i], low[i], low[j], top[j]))
    make(p, bm, color, smooth=60)
for az, el, r, c, sx in ((-105, 44, 11, "green", 1.6), (15, 40, 12, "green", 1.5), (135, 42, 12, "green", 1.6), (-45, 66, 8, "green", 1.7), (75, 68, 7, "lime", 1.5), (-160, 26, 9, "green", 1.6), (-55, 27, 9, "green", 1.7), (75, 27, 10, "green", 1.6)):
    turf(az, el, r, c, sx=sx)
p.finish()

# ---- mountain: wavy layers, each dark at its foot, and a white cap
p = Piece("Mountain", budget=300)
wave = lambda k, a: math.radians(6) * math.sin(3 * a + k) + math.radians(4) * math.sin(5 * a + 2 * k) if k in (2, 3) else 0
for band, color in (((0, 1), "mint"), ((2,), "mint"), ((3, 4), "white")):
    bm, bands = dome(100, [(10, 22), (26, 22), (42, 22), (61, 22), (77, 22), (90, 1)], wave, .06)
    bmesh.ops.delete(bm, geom=[f for k, b in enumerate(bands) if k not in band for f in b], context="FACES")
    make(p, bm, color, smooth=180, shade=color == "mint")
p.finish()
