"""Trees, bush, rocks and grass. They repeat dozens of times, so hidden faces are cut away."""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from kit import Piece


def make(p, bm, color, smooth=80, shade=True, fix=True):
    if fix: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("piece"); bm.to_mesh(me); bm.free()
    return p.add(bpy.data.objects.new("piece", me), color, smooth=smooth, shade=shade)


def puffs(p, balls):
    """Leaf balls (x, y, z, width, height, colour): faces that lie inside a neighbour are cut away."""
    for i, (x, y, z, w, h, color) in enumerate(balls):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)
        turn = Matrix.Rotation(i * 1.7, 3, "Z")
        for v in bm.verts:
            c = turn @ v.co; v.co = (x + c.x * w, y + c.y * w, z + c.z * h)
        inside = lambda v: any(j != i and ((v.co.x - q[0]) ** 2 + (v.co.y - q[1]) ** 2) / q[3] ** 2 + ((v.co.z - q[2]) / q[4]) ** 2 < .205 for j, q in enumerate(balls))
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(inside(v) for v in f.verts)], context="FACES")
        make(p, bm, color, fix=False)
        p.hull("ball", (w * 2 + h) / 3, (x, y, z), color=color, ghost=True)


def trunk(p, points, radii, color="wood", sides=7):
    """Fat trunk with roots that flare out. Hull: 2.6 thick."""
    p.tube(points, radii, color=color, sides=sides, steps=1)
    p.hull("cyl", (2.6, points[-1][2] + .5), (0, 0, points[-1][2] / 2 - .25), color="wood")


# ---- A: big fluffy tree with apples
p = Piece("TreeRoundA", budget=500)
trunk(p, [(0, 0, -.5), (0, 0, .7), (.15, 0, 3), (0, 0, 8)], [1.95, 1.25, 1.0, 1.3])
puffs(p, [(0, 0, 12.6, 10, 10.6, "green"), (3.1, -.9, 9.4, 6.2, 5.6, "green"), (-3.3, -.4, 9.8, 5.8, 5.6, "green"), (.4, 2.8, 9.9, 6.2, 5.8, "green"), (-1.9, -2.6, 13.7, 5.2, 4.8, "green")])
for x, y, z in ((1.6, -4.8, 12.2), (-3.9, -3.0, 10.6), (4.6, 2.2, 12.8), (-3.4, 3.9, 12.6)): p.ball(1.9, (x, y, z), "red", detail=1, smooth=80)
p.finish()

# ---- B: tall wobbly tree, three scoops that lean over
p = Piece("TreeRoundB", budget=500)
trunk(p, [(0, 0, -.5), (0, 0, .7), (-.2, 0, 3), (0, 0, 6)], [1.9, 1.2, .95, 1.2], "crust")
puffs(p, [(0, 0, 7.6, 11.6, 6.6, "darkgreen"), (.8, .2, 11.6, 9, 6.2, "darkgreen"), (.1, 0, 15.2, 6.4, 5.8, "darkgreen")])
p.ball((1.7, 2.1, 1.7), (-3.3, -1.7, 14.05), "yellow", rot=(-15, 0, -40), detail=2)      # a bird that owns this tree
p.cyl(.36, .8, (-4.05, -2.6, 14.15), "darkorange", rot=(95, 0, -40), top=0, sides=4, bevel=0, smooth=0)
p.plate([(-.3, 0), (.3, 0), (.5, 1), (-.5, 1)], .25, (-2.75, -1.05, 14.3), "amber", rot=(-55, 0, -40), bevel=0)
for x, y in ((-4.09, -2.06), (-3.51, -2.54)): p.ball(.46, (x, y, 14.5), "black", detail=1, shade=False)
p.finish()

# ---- C: two flat clouds of lime leaves on a forked trunk
p = Piece("TreeRoundC", budget=500)
trunk(p, [(0, 0, -.5), (0, 0, .7), (0, 0, 3), (-1.2, 0, 6.5), (-2, 0, 9.5)], [1.95, 1.25, 1.05, .9, .8], "brown")
p.tube([(0, 0, 3.8), (1.9, 0, 6), (3.2, 0, 8)], [.7, .65, .6], color="brown", sides=6, steps=1)
puffs(p, [(-1.4, 0, 13.2, 9.4, 9.4, "lettuce"), (3.2, -.3, 9.8, 6, 5, "lettuce"), (-3.6, .6, 11, 5.4, 5, "lettuce"), (1.8, .8, 13.4, 6.4, 5.8, "lettuce")])
p.finish()


def skirt(p, z, r, h, color, at=(0, 0), n=7, tilt=(0, 0), top=0.0, spin=0):
    """One layer of a pine: a cone with a wavy hem that curls under."""
    bm = bmesh.new(); m = n * 2
    ang = [2 * math.pi * i / m + spin for i in range(m)]
    hem = [bm.verts.new((r * (1 if i % 2 else .84) * math.cos(a), r * (1 if i % 2 else .84) * math.sin(a), 0 if i % 2 else h * .1)) for i, a in enumerate(ang)]
    mid = [bm.verts.new((r * .52 * math.cos(ang[i]), r * .52 * math.sin(ang[i]), h * .52)) for i in range(1, m, 2)]
    tip = bm.verts.new((0, 0, h)); low = bm.verts.new((0, 0, h * .22))
    for i in range(n):
        a, b, c, d = hem[2 * i], hem[2 * i + 1], hem[(2 * i + 2) % m], hem[(2 * i + 3) % m]
        u, v = mid[i], mid[(i + 1) % n]
        for f in ((b, c, u), (c, d, v), (c, v, u), (u, v, tip), (b, low, c), (c, low, d)): bm.faces.new(f)
    bm.transform(Matrix.Translation((*at, z)) @ Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y"))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    p.hull("cyl", (r * 1.7, h * .6), (*at, z + h * .35), color=color, ghost=True)
    return make(p, bm, color, smooth=50)


# ---- pines
p = Piece("TreePineA", budget=400)
trunk(p, [(0, 0, -.5), (0, 0, .7), (0, 0, 5)], [1.8, 1.25, 1.1], "brown")
skirt(p, 3, 5.5, 7.6, "darkgreen")
skirt(p, 7.4, 4.4, 6.6, "green", spin=.4)
skirt(p, 11.6, 3.2, 7.2, "lettuce", spin=.9)
p.finish()

p = Piece("TreePineB", budget=400)
trunk(p, [(0, 0, -.5), (0, 0, .7), (0, 0, 5)], [1.8, 1.25, 1.1], "crust")
skirt(p, 2.8, 5.5, 6.4, "forest", tilt=(0, -3))
skirt(p, 6.2, 4.7, 6, "darkgreen", spin=.5, at=(.2, 0), tilt=(0, 5))
skirt(p, 9.8, 3.8, 5.4, "forest", spin=.2, at=(.5, 0), tilt=(0, 9))
skirt(p, 12.9, 2.8, 6.2, "darkgreen", spin=.7, at=(1, 0), tilt=(0, -16))
p.finish()

# ---- bush with berries
p = Piece("Bush", budget=250)
puffs(p, [(-.3, 0, 1.5, 5.3, 5, "green"), (2.2, -.8, .9, 3.6, 3.7, "green"), (-2.4, .9, .9, 3.4, 3.4, "green")])
for x, y, z in ((-1, -2.35, 2.3), (2.5, -2.45, 1.4), (.8, 2.1, 2.7)): p.ball(1, (x, y, z), "hotpink", detail=1, smooth=80)
p.cull(lambda c, n: c.z < 0)
p.finish()


def stone(p, at, size, color, seed, count=13, bevel=0, moss=None):
    rnd = random.Random(seed); bm = bmesh.new()
    for i in range(count):
        z = 1 - 2 * (i + .5) / count; a = i * 2.4 + rnd.uniform(-.3, .3); r = math.sqrt(1 - z * z)
        bm.verts.new((at[0] + r * math.cos(a) * size[0] / 2, at[1] + r * math.sin(a) * size[1] / 2, at[2] + z * size[2] / 2))
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(16), verts=bm.verts, edges=bm.edges)
    for v in bm.verts: v.co.z = max(v.co.z, -.3)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect="EDGES", profile=.5)
    if moss:                                # a thick green cap that hugs the stone from height `moss` up
        cap = bm.copy(); mid = Vector(at)
        for v in cap.verts: v.co = mid + (v.co - mid) * 1.05
        for low in (0, .55):                # one cut for the hem, one for the roll above it
            bmesh.ops.bisect_plane(cap, geom=cap.verts[:] + cap.edges[:] + cap.faces[:], plane_co=(at[0], at[1], moss + low), plane_no=(.22, .12, 1), clear_inner=low == 0)
        for v in {v for e in cap.edges if e.is_boundary for v in e.verts}: v.co.x, v.co.y = at[0] + (v.co.x - at[0]) * .9, at[1] + (v.co.y - at[1]) * .9
        make(p, cap, "lettuce", smooth=70)
    return make(p, bm, color, smooth=30)

p = Piece("Rock", budget=250)
stone(p, (-.6, .5, 1.7), (5.6, 5.4, 6.4), "grey", 2, count=11, bevel=.4, moss=3.3)
stone(p, (2.2, -1.4, .9), (3.3, 3.1, 3.2), "steel", 5, count=8, bevel=.22, moss=1.5)
stone(p, (-2.6, -2.2, .4), (2, 1.8, 1.9), "steel", 8, count=8)
p.hull("box", (4.6, 4.4, 4.8), (-.6, .5, 2.2), color="grey"); p.hull("box", (2.6, 2.4, 2.6), (2.2, -1.4, 1.1), color="steel")
p.cull(lambda c, n: c.z < .02 and n.z < -.3)
p.finish()


# ---- tuft: five fat blades and three flowers
p = Piece("Tuft", budget=120)
bm = bmesh.new()
for a, lean, h, r in ((20, .9, 1.35, .3), (100, .7, 1.5, .3), (170, 1.0, 1.2, .3), (235, .8, 1.1, .28), (305, .9, 1.4, .3)):
    d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)); s = Vector((-d.y, d.x, 0))
    base = [bm.verts.new(d * .15 + s * r), bm.verts.new(d * .15 - s * r), bm.verts.new(d * .15 + d * r * 1.3)]
    mid = [bm.verts.new(v.co + d * lean * .35 + Vector((0, 0, h * .6))) for v in base]
    tip = bm.verts.new(d * (lean + .35) + Vector((0, 0, h)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((base[i], base[j], mid[j], mid[i])); bm.faces.new((mid[i], mid[j], tip))
make(p, bm, "lettuce", smooth=50)
for x, y, z, color, r in ((-.65, -.75, 1.25, "hotpink", .62), (.75, -.6, 1.05, "white", .55), (.1, .95, 1.4, "yellow", .58)):
    out = Vector((x, y, 0)).normalized(); up = (out * .45 + Vector((0, 0, 1))).normalized()
    side = up.orthogonal().normalized(); fwd = up.cross(side); c = Vector((x, y, z))
    bm = bmesh.new(); hub = bm.verts.new(c)
    ring = [bm.verts.new(c + (side * math.cos(t) + fwd * math.sin(t)) * r * (1 if i % 2 else .72) + up * (.1 if i % 2 else 0)) for i, t in enumerate(math.pi * k / 5 for k in range(10))]
    for i in range(10): bm.faces.new((hub, ring[i], ring[(i + 1) % 10]))
    make(p, bm, color, smooth=0, shade=False, fix=False)
    bm = bmesh.new(); t = bm.verts.new(c + up * .28)       # heart
    q = [bm.verts.new(c + (side * math.cos(k * math.pi / 2) + fwd * math.sin(k * math.pi / 2)) * .24 + up * .02) for k in range(4)]
    for i in range(4): bm.faces.new((q[i], q[(i + 1) % 4], t))
    make(p, bm, "orange" if color == "yellow" else "amber", smooth=0, shade=False, fix=False)
    bm = bmesh.new(); foot = Vector((x * .35, y * .35, 0))    # stalk opens into the leaves under the petals
    lo = [bm.verts.new(foot + Vector((math.cos(k * 2.094), math.sin(k * 2.094), 0)) * .13) for k in range(3)]
    hi = [bm.verts.new(c - up * .02 + (side * math.cos(k * 2.094) + fwd * math.sin(k * 2.094)) * r * .6) for k in range(3)]
    for i in range(3): bm.faces.new((lo[i], lo[(i + 1) % 3], hi[(i + 1) % 3], hi[i]))
    make(p, bm, "darkgreen", smooth=0)
p.finish()
