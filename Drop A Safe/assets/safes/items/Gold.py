"""Gold: the show-off's treasure vault. Barrel-vaulted roof, fluted columns, arched door, red enamel."""
import math
import bmesh
from mathutils import Vector
from kit import Safe

i = Safe("Gold")
F = -2.25                                      # front face of the body


def cull(obj, *directions):
    """Drop flat faces that are buried in another piece, to save triangles."""
    turn = obj.rotation_euler.to_matrix()
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.normal_update()
    dead = [f for f in bm.faces if any((turn @ f.normal).dot(Vector(d)) > 0.99 for d in directions)]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(obj.data); bm.free()


UP, DOWN, FRONT, BACK = (0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0)


def arch(w, foot, spring, rise, n=12):
    """Outline of an arched panel: straight sides up to `spring`, then a round top."""
    top = [(w * math.cos(math.pi * k / n), spring + rise * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return [(-w, foot), (w, foot)] + top


def coin(at, r, turn=0, face="amber", s=1.0, fine=0):
    """Scalloped coin with a chunky dollar sign. turn: 0 faces the front, 180 the back, +-90 the sides."""
    a = math.radians(turn)
    def p(d): return (at[0] + d * math.sin(a), at[1] - d * math.cos(a), at[2])
    inward = (-math.sin(a), math.cos(a), 0)
    rim = [(r * (1 if k % 2 else 0.88) * math.cos(math.pi * k / 8), r * (1 if k % 2 else 0.88) * math.sin(math.pi * k / 8)) for k in range(16)]
    cull(i.plate(rim, 0.3, p(0), "palegold", rot=(0, 0, turn), bevel=0, smooth=0), inward)
    cull(i.cyl(r * 0.8, 0.2, p(0.12), face, rot=(90, 0, turn), sides=14, bevel=0), inward)
    S = [(0.33, 0.30), (0.0, 0.47), (-0.33, 0.25), (0, 0), (0.33, -0.25), (0, -0.47), (-0.33, -0.30)]
    i.tube([(x * r * s, 0, z * r * s) for x, z in S], 0.14 * r * s, p(0.27), "darkred", rot=(0, 0, turn), sides=5 if fine else 4, steps=2)
    i.box((0.17 * r * s, 0.16, 1.4 * r * s), p(0.24), "darkred", rot=(0, 0, turn), bevel=0)


# body: gold barrel vault held by three gold ribs, on a stepped base
cull(i.plate(arch(2.1, -1.9, 0.35, 1.85), 4.3, (0, 0, 0), "gold", bevel=0), FRONT, BACK, DOWN)
for y, d in ((-1.9, 0.7), (1.9, 0.7)):
    cull(i.plate(arch(2.32, -1.9, 0.35, 2.05), d, (0, y, 0), "gold", bevel=0.12, segments=1), DOWN)
cull(i.plate(arch(2.24, -1.9, 0.35, 1.98), 0.55, (0, 0, 0), "red", bevel=0), DOWN)
i.box((5.3, 5.2, 0.45), (0, 0, -1.98), "darkgold", bevel=0.14, segments=1)
cull(i.box((4.95, 4.85, 0.35), (0, 0, -1.7), "gold", bevel=0.1, segments=1), DOWN)

for x in (-1, 1):
    for y in (-1, 1):
        # fluted corner column with a ball on top
        px, py = x * 2.25, y * 2.05
        flute = [((0.4 if k % 2 else 0.31) * math.cos(math.pi * k / 7), (0.4 if k % 2 else 0.31) * math.sin(math.pi * k / 7)) for k in range(14)]
        cull(i.plate(flute, 2.2, (px, py, -0.65), "gold", rot=(90, 0, 0), bevel=0, smooth=0), UP, DOWN)
        i.cyl(0.52, 0.42, (px, py, -1.57), "darkgold", sides=8, bevel=0)
        i.cyl(0.42, 0.34, (px, py, 0.5), "darkgold", top=0.55, sides=8, bevel=0)
        i.lathe([(0.2, -0.33), (0.36, -0.1), (0.33, 0.16), (0, 0.36)], (px, py, 0.95), "palegold", sides=9, smooth=80)
        # claw and ball foot
        fx, fy = x * 2.0, y * 1.95
        i.lathe([(0.36, -2.8), (0.58, -2.55), (0.4, -2.12)], (fx, fy, 0), "palegold", sides=9)
        for t in (-35, 35):
            a = math.atan2(y, x) + math.radians(t)
            c, s = math.cos(a), math.sin(a)
            i.tube([(fx + r * c, fy + r * s, z) for r, z in ((0.35, -2.05), (0.66, -2.42), (0.52, -2.74))], (0.22, 0.19, 0.09), color="darkgold", sides=4, steps=1)

# arched door
cull(i.plate(arch(1.62, -1.45, 0.3, 1.62), 0.3, (0, F - 0.05, 0), "darkred", bevel=0), BACK)
cull(i.plate(arch(1.45, -1.32, 0.3, 1.45), 0.4, (0, F - 0.2, 0), "palegold", bevel=0.1, segments=1), BACK)
cull(i.plate(arch(1.2, -1.1, 0.3, 1.18), 0.3, (0, F - 0.32, 0), "red", bevel=0), BACK)
for z in (-0.9, 0.45):                         # hinges
    i.cyl(0.22, 0.7, (-1.66, F - 0.3, z), "darkgold", sides=8, bevel=0)
    cull(i.box((0.7, 0.2, 0.36), (-1.3, F - 0.4, z), "darkgold", bevel=0.05, segments=1), BACK)
# combination dial with a coin for a knob
cull(i.cyl(1.08, 0.3, (0, F - 0.5, 0.42), "gold", rot=(90, 0, 0), sides=18, bevel=0), BACK)
cull(i.cyl(0.98, 0.3, (0, F - 0.55, 0.42), "darkred", rot=(90, 0, 0), sides=18, bevel=0), BACK)
for k in range(8):
    a = math.radians(45 * k)
    cull(i.box((0.13, 0.14, 0.22), (0.84 * math.sin(a), F - 0.7, 0.42 + 0.84 * math.cos(a)), "palegold", rot=(0, 45 * k, 0), bevel=0), BACK)
coin((0, F - 0.76, 0.42), 0.7, fine=1)
# fat lever under the dial
cull(i.cyl(0.26, 0.5, (0.5, F - 0.55, -0.88), "darkgold", rot=(90, 0, 0), sides=10, bevel=0), BACK)
i.tube([(0.5, F - 0.8, -0.88), (-0.75, F - 0.8, -0.88)], (0.19, 0.15), color="gold", sides=8, steps=1)
i.ball(0.44, (-0.75, F - 0.8, -0.88), "palegold", detail=2)
i.ball(0.5, (0.5, F - 0.8, -0.88), "darkgold", detail=1)

# back: framed enamel panel with a coin. Sides: a coin on the middle rib
cull(i.plate(arch(1.55, -1.4, 0.3, 1.5), 0.3, (0, 2.25, 0), "palegold", bevel=0.08, segments=1), FRONT)
cull(i.plate(arch(1.28, -1.15, 0.3, 1.23), 0.3, (0, 2.33, 0), "red", bevel=0), FRONT)
coin((0, 2.5, 0.25), 0.9, 180)
for x in (-1, 1):
    coin((x * 2.22, 0, -0.45), 0.85, 90 * x)

# the loot he couldn't fit inside
i.box((2.15, 2.15, 0.5), (0, 0, 2.3), "red", bevel=0.14, segments=1)
def bar(at, turn, color): return i.box((1.75, 0.8, 0.45), at, color, rot=(0, 0, turn), bevel=0.07, segments=1, taper=0.78)
cull(bar((-0.05, -0.48, 2.76), 4, "gold"), DOWN)
cull(bar((0.05, 0.45, 2.76), -5, "amber"), DOWN)
bar((0, 0, 3.17), 24, "palegold")
i.finish()
