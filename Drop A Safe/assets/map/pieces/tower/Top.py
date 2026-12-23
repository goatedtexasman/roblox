"""THE TOP OF THE TOWER: the giant golden safe and the crane on its roof."""
import math
import bmesh
from mathutils import Matrix, Vector
from kit import Piece

R = math.radians


def star(r, inner=.45, turn=0):
    return [((r if k % 2 == 0 else r * inner) * math.sin(R(turn + k * 36)), (r if k % 2 == 0 else r * inner) * math.cos(R(turn + k * 36))) for k in range(10)]


def bar(p, a, b, w, color, h=None, ends=False, **kw):
    """Square bar from point a to point b."""
    a, b = Vector(a), Vector(b); d = b - a
    o = p.box((w, h or w, d.length), color=color, **{"bevel": 0, **kw})
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.location = (a + b) / 2
    if ends: return o
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > .9], context="FACES"); bm.to_mesh(o.data); bm.free()
    return o


def trim(o, test):
    """Delete the faces nobody can see. test(centre, normal) in the piece's own space, before it is turned."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[q for q in bm.faces if test(q.calc_center_median(), q.normal)], context="FACES")
    bm.to_mesh(o.data); bm.free(); return o


def dome(p, r, h, at, color, sides=6, rot=(90, 0, 0), **kw):
    """Low stud that looks round, without a back."""
    return trim(p.lathe([(r, 0), (0, h)], at, color, rot, sides, **{"smooth": 80, **kw}), lambda c, n: abs(n.z) > .999)


def ribbon(p, profile, half, axis, color):
    """Rounded edge of the safe: outline [(a, b), ...] pulled along x or z, only the outside."""
    bm = bmesh.new()
    put = (lambda a, b, t: (t, a, b)) if axis == "x" else (lambda a, b, t: (a, b, t))
    rows = [[bm.verts.new(put(a, b, t)) for t in (-half, half)] for a, b in profile]
    for u, v in zip(rows, rows[1:]): bm.faces.new((u[0], u[1], v[1], v[0]))
    o = p._mesh(bm, (0, 0, 35), (0, 0, 0), (1, 1, 1), color=color, smooth=50)
    if sum(q.normal.dot(q.center) for q in o.data.polygons) < 0: o.data.flip_normals()
    return o


# ---- the landmark: pedestal, plate and safe. Everything is made for the front, then turned.
p = Piece("TopSafe", budget=3000)
p.box((8.6, 8.6, 19.6), (0, 0, 10), "indigo", bevel=0)
p.box((9.9, 9.9, 1.8), (0, 0, .9), "darkpurple", bevel=.4, segments=1)
p.box((9.9, 9.9, 1.6), (0, 0, 19.3), "darkpurple", bevel=.4, segments=1)
post = [(.95, .6), (.6, .95), (-.6, .95), (-.95, .6), (-.95, -.6), (-.6, -.95), (.6, -.95), (.95, -.6)]
side = [trim(p.plate(post, 17, (-3.95, -3.95, 10), "purple", rot=(90, 0, 0), bevel=0), lambda c, n: abs(n.y) > .9),
        trim(p.plate(star(2.3, .5, 8), .5, (0, -4.35, 14.6), "yellow", bevel=0), lambda c, n: n.y > .9)]
for z in (4.2, 6.6, 9.0): side.append(trim(p.plate([(-1.9, -1.1), (0, .4), (1.9, -1.1), (1.9, .1), (0, 1.6), (-1.9, .1)], .5, (0, -4.35, z), "cyan", glow=True, bevel=0), lambda c, n: n.y > .9))
side.append(p.plate([(-4.6, 0), (0, -4.6), (0, 0)], 1.5, (-4.3, -4.3, 20.2), "purple", rot=(0, 0, 45), bevel=0))      # bracket under the plate
p.spin(4, *side)
p.box((20, 20, 2), (0, 0, 21), "darkpurple", bevel=.5, segments=1)
bulbs = [dome(p, .75, .5, (x, -9.95, 21), "cyan", glow=True) for x in (-6, 0, 6)]
p.spin(4, *bulbs)

p.box((24, 24, 24), (0, 0, 35), "amber", bevel=0)
round_edge = [(9.6, 11.9), (9.95, 12.55), (10.6, 12.8), (11.8, 12.8), (12.5, 12.5), (12.8, 11.8), (12.8, 10.6), (12.55, 9.95), (11.9, 9.6)]
edge = [ribbon(p, [(-a, -b) for a, b in round_edge], 9.5, "z", "gold")]
for up in (-1, 1): edge.append(ribbon(p, [(-a, b * up) for a, b in round_edge], 9.5, "x", "gold"))
for up in (-1, 1):                                                          # corner caps, without the parts inside the safe
    cap = trim(p.box((4.7, 4.7, 4.7), (-10.65, -10.65, 35 + up * 10.65), "palegold", bevel=0), lambda c, n: False)
    bm = bmesh.new(); bm.from_mesh(cap.data)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=1.1, segments=2, profile=.5, affect="EDGES")
    bm.to_mesh(cap.data); bm.free()
    edge.append(trim(cap, lambda c, n: max(n.x, n.y, -n.z * up) > .97))
p.spin(4, *edge)

door = [trim(p.lathe([(9.4, .1), (8.95, 1.4), (7.4, 1.4), (7.2, .7)], (0, -11.8, 35), "palegold", rot=(90, 0, 0), sides=18, smooth=30), lambda c, n: c.xy.length < 1),
        trim(p.cyl(7.35, .3, (0, -12.5, 35), "red", rot=(90, 0, 0), sides=18, bevel=0, shade=False), lambda c, n: n.z < .9),
        p.torus(4.3, .6, (0, -13.7, 35), "gold", rot=(90, 0, 0), sides=12, ring=5),
        trim(p.lathe([(2.5, .8), (2.4, 1.4), (1.7, 1.8), (1.5, 2.6)], (0, -11.8, 35), "gold", rot=(90, 0, 0), sides=8, smooth=30), lambda c, n: abs(n.z) > .99),
        p.lathe([(1.6, -.1), (1.15, .5), (0, .7)], (0, -14.35, 35), "cyan", glow=True, rot=(90, 0, 0), sides=8, smooth=60)]
for k in range(5):
    a = R(90 + 72 * k); c, s = math.cos(a), math.sin(a)
    door.append(bar(p, (c * 1.2, -13.7, 35 + s * 1.2), (c * 5.4, -13.7, 35 + s * 5.4), .85, "gold"))
    door.append(trim(bar(p, (c * 5.1, -13.7, 35 + s * 5.1), (c * 6.4, -13.7, 35 + s * 6.4), 1.35, "palegold", ends=True, taper=.8), lambda c, n: False))
for k in range(6):
    a = R(60 * k); door.append(dome(p, .62, .5, (8.2 * math.cos(a), -13.12, 35 + 8.2 * math.sin(a)), "darkgold"))
for z in (29.6, 40.4):                                                      # hinges
    door.append(trim(p.cyl(1.25, 4.2, (-9.3, -12.7, z), "darkgold", sides=8, bevel=0), lambda c, n: c.y > .8))
p.spin(2, *door)

dollar = [trim(p.lathe([(8.4, .1), (7.95, 1.2), (7.0, 1.2), (6.8, .6)], (0, -11.8, 35), "palegold", rot=(90, 0, 0), sides=18, smooth=30), lambda c, n: c.xy.length < 1),
          trim(p.cyl(6.95, .3, (0, -12.4, 35), "red", rot=(90, 0, 0), sides=18, bevel=0, shade=False), lambda c, n: n.z < .9),
          p.tube([(2.8, -12.6, 37.3), (.9, -12.6, 39.0), (-1.7, -12.6, 38.6), (-2.6, -12.6, 36.6), (0, -12.6, 35), (2.6, -12.6, 33.4), (1.7, -12.6, 31.4), (-.9, -12.6, 31.0), (-2.8, -12.6, 32.7)],
                 .85, color="yellow", sides=4, steps=2, smooth=50),
          trim(p.box((1.3, 1.1, 2.4), (0, -12.6, 40), "yellow", bevel=0), lambda c, n: n.y > .9 or n.z < -.9), trim(p.box((1.3, 1.1, 2.4), (0, -12.6, 30), "yellow", bevel=0), lambda c, n: n.y > .9 or n.z > .9)]
for o in list(dollar):
    for turn in (90, 270):
        c = o.copy(); c.data = o.data; c.matrix_basis = Matrix.Rotation(R(turn), 4, "Z") @ o.matrix_basis; p.pieces.append(c)
    p.pieces.remove(o)
p.cull(lambda c, n: c.z > 22 and max(abs(c.x), abs(c.y), abs(c.z - 35)) < 11.98)
p.cull(lambda c, n: 19.7 < c.z < 20.2 and max(abs(c.x), abs(c.y)) < 5 and n.z > .3)
p.cull(lambda c, n: c.z < .05 and n.z < -.9 or 21.9 < c.z < 22.01 and n.z > .9)
p.cull(lambda c, n: c.z > 22 and 12.38 < max(abs(c.x), abs(c.y)) < 12.53 and max(abs(n.x), abs(n.y)) > .99 and max(min(abs(c.x), abs(c.y)), abs(c.z - 35)) < .5)
p.cull(lambda c, n: 1.8 < c.z < 18.4 and max(abs(c.x), abs(c.y)) < 4.2)
p.cull(lambda c, n: c.z < 22 and abs(c.z - 21) < .7 and max(abs(c.x), abs(c.y)) < 9.6)
p.hull("box", (10, 10, 20), (0, 0, 10), color="indigo"); p.hull("box", (20, 20, 2), (0, 0, 21), color="darkpurple")
p.hull("box", (26, 26, 26), (0, 0, 35), color="gold")
p.cull(lambda c, n: c.z > 22 and min(abs(c.x), abs(c.y)) < 10 and abs(c.z - 35) < 10 and 11.7 < max(abs(c.x), abs(c.y)) < 12 and max(abs(n.x), abs(n.y)) > .99 and max(min(abs(c.x), abs(c.y)), abs(c.z - 35)) > 1)
p.finish()

# ---- the crane on the roof, driven by a rubber duck
p = Piece("TopCrane", budget=2500)
p.box((6.4, 6.4, .9), (0, 0, .4), "charcoal", bevel=.25, segments=1)
for x in (-1.38, 1.38):
    for y in (-1.38, 1.38): p.box((.7, .7, 24), (x, y, 12), "yellow", bevel=0)
for k in range(5):
    z = 1 + k * 4.2; s = 1 if k % 2 else -1
    p.box((3.6, 3.6, .7), (0, 0, z + 4.2), "charcoal", bevel=0)
    for t in (-1.45, 1.45):
        bar(p, (-1.5 * s, t, z + .3), (1.5 * s, t, z + 3.9), .45, "yellow"); bar(p, (t, 1.5 * s, z + .3), (t, -1.5 * s, z + 3.9), .45, "yellow")
p.box((4.6, 4.6, 1.3), (0, 0, 22.3), "charcoal", bevel=.3, segments=1)
N = 15; W = 68.4 / N
for k in range(N):                                                          # arm: striped chords and a zigzag
    x = -34.2 + W * (k + .5); c = "charcoal" if k % 2 else "yellow"
    for y in (-1.5, 1.5):
        p.box((W, .8, .8), (x, y, 23), c, bevel=0)
        bar(p, (x - W / 2, y * .9, 23.2), (x, 0, 25.7), .4, "yellow"); bar(p, (x, 0, 25.7), (x + W / 2, y * .9, 23.2), .4, "yellow")
p.box((68.4 - W, .8, .8), (0, 0, 25.8), "yellow", bevel=0)
for x in (-34.1, 34.1): p.box((.8, 3.8, 1.3), (x, 0, 23), "red", bevel=.2, segments=1)
for x in (-1.5, 1.5):
    for y in (-1.3, 1.3): bar(p, (x, y, 23), (x * .25, y * .25, 32.6), .6, "yellow")
p.box((1.5, 1.5, .8), (0, 0, 32.6), "charcoal", bevel=.2, segments=1)
p.lathe([(.85, 32.9), (.95, 33.8), (.6, 34.7), (0, 35)], color="red", glow=True, sides=10, smooth=60)
for x in (-28, 26): bar(p, (0, 0, 32.4), (x, 0, 25.9), .35, "charcoal")
# cabin
p.box((5, 4.6, .8), (4.5, 0, 16.9), "charcoal", bevel=.2, segments=1)
p.box((4.6, 4.2, 4.6), (4.5, 0, 19.5), "yellow", bevel=.45, segments=1)
p.box((5.2, 4.8, .7), (4.5, 0, 22.1), "charcoal", bevel=.2, segments=1)
p.box((3.4, .4, 2.6), (4.5, -2.0, 19.9), "navy", bevel=0, shade=False); p.box((3.4, .4, 2.6), (4.5, 2.0, 19.9), "sky", bevel=0, shade=False)
p.box((.4, 3.2, 2.6), (6.7, 0, 19.9), "sky", bevel=0, shade=False)
p.box((3.9, 1.0, .5), (4.5, -2.4, 18.5), "charcoal", bevel=.12, segments=1)
p.ball((2.1, 1.9, 1.9), (4.3, -2.5, 19.9), "lemon", detail=2)                 # the driver
p.ball((1.2, 1.0, .5), (4.3, -3.4, 19.65), "orange", detail=2)
for s in (1, -1): p.ball((.5, .3, .6), (4.3 + s * .45, -3.32, 20.2), "black", detail=1, shade=False)
p.lathe([(1.25, 20.45), (1.05, 20.6), (.95, 21.2), (0, 21.6)], (4.3, -2.5, 0), "red", sides=10, smooth=60)
# counterweight
p.box((6.6, 3.4, .8), (-28, 0, 22.4), "charcoal", bevel=.2, segments=1)
for k in (-1, 0, 1): p.box((2.0, 6.4 - abs(k) * .5, 6.2 - abs(k) * .7), (-28 + k * 2.1, 0, 19.1 + abs(k) * .3), "red" if k == 0 else "lightgrey", bevel=.4, segments=1)
# trolley, cable, anvil
p.box((3.4, 4.2, .9), (26, 0, 22.4), "red", bevel=.25, segments=1)
for y in (-.5, .5): p.cyl(.18, 18.6, (26, y, 13), "charcoal", sides=5, bevel=0)
p.box((1.8, 1.8, 1.6), (26, 0, 4.0), "red", bevel=.3, segments=1)
p.torus(1.3, .42, (26, 0, 2.4), "steel", rot=(90, 0, 0), sides=10, ring=5)
p.cull(lambda c, n: abs(c.x - 4.3) < 1.3 and 18.9 < c.z < 21.8 and -2.05 < c.y < -.9)
p.cull(lambda c, n: n.z < -.9 and c.z < .05 and abs(c.x) < 4)
p.box((9.4, 6.6, 1.5), (26, 0, -5.25), "darkstorm", bevel=.4, segments=1, taper=.9)
p.box((7.6, 5.0, 1.0), (26, 0, -4.2), "darkstorm", bevel=0, taper=.65)
p.box((4.2, 3.0, 3.4), (26, 0, -2.7), "darkstorm", bevel=.3, segments=1)
p.box((4.4, 3.2, 1.2), (26.2, 0, -1.5), "darkstorm", bevel=0, taper=1.6)
p.box((9.2, 6.2, 2.6), (27.4, 0, .2), "storm", bevel=.45, segments=1)
p.box((8.6, 5.6, .5), (27.4, 0, 1.45), "steel", bevel=.15, segments=1)
p.tube([(23.4, 0, .1), (21.4, 0, .25), (19.4, 0, .75), (17.4, 0, 1.6)], [2.0, 1.65, 1.0, .25], color="steel", sides=9, steps=2)   # horn
arrow = [(0, -1.15), (1.5, .1), (.65, .1), (.65, 1.05), (-.65, 1.05), (-.65, .1), (-1.5, .1)]
p.plate(arrow, 6.36, (27.4, 0, .15), "yellow", bevel=0, shade=False)
p.cull(lambda c, n: abs(n.x) > .9 and 1 < abs(c.y) < 2 and abs(c.x) < 34 and 22.5 < c.z < 23.5)
p.finish()
