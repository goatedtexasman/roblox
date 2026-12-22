import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from kit import Item

i = Item("Moon", size=3.8)
R = 1.75
random.seed(7)
CUT = Vector((0.36, -0.9, 0.3)).normalized()     # the side it was snapped off: faces the front
# Breaks: (outward direction, how far from the centre). Each is a big lumpy blob, so the face it leaves is rough
BREAKS = [(CUT, -0.05), (Vector((0.85, 0.1, 0.5)).normalized(), 0.6), (Vector((0.12, 0, -1)).normalized(), 1.0)]
BLOB = 3.0
BITES = [(n * (d + BLOB), BLOB) for n, d in BREAKS]


def raw(bm):
    me = bpy.data.meshes.new("m"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("m", me); bpy.context.scene.collection.objects.link(o); return o


bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=R)
for v in bm.verts:
    n = v.co.normalized(); v.co *= 1 + 0.015 * math.sin(5 * n.x + 2) * math.cos(4 * n.y + 3 * n.z)
moon = raw(bm); gone = [moon]
for c, r in BITES:
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
    for v in bm.verts: v.co = v.co * random.uniform(0.95, 1.045) + c
    bite = raw(bm); gone.append(bite)
    m = moon.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = bite; m.solver = "EXACT"
me = bpy.data.meshes.new_from_object(moon.evaluated_get(bpy.context.evaluated_depsgraph_get()))
for o in gone: bpy.data.objects.remove(o)
# split into crust and broken inside
for inside in (False, True):
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [f for f in bm.faces if (f.calc_center_median().length < R * 0.94 or
            f.normal.dot(f.calc_center_median().normalized()) < 0.93) != inside]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    i.add(raw(bm), "moonshade" if inside else "moon", smooth=0 if inside else 60)

# Glowing core crystals, bursting out of the break
rot = CUT.to_track_quat("Z", "Y").to_matrix()
for dx, dy, h, r, tilt in ((-0.2, 0, 2.0, 0.44, 0), (0.35, 0.05, 1.7, 0.36, 34), (-0.7, 0.2, 1.5, 0.33, 24), (0.05, -0.45, 1.5, 0.32, 30), (-0.2, 0.6, 1.7, 0.33, 34), (-0.7, -0.4, 1.15, 0.27, 28)):
    ax = Vector((-dy, dx, 0)) if dx or dy else Vector((1, 0, 0))
    c = i.lathe([(0, 0), (r * 0.8, 0), (r, h * 0.62), (0, h)], color="cyan", sides=6, glow=True, smooth=0)
    c.data.transform(Matrix.Translation(rot @ Vector((dx, dy, -0.5))) @ rot.to_4x4() @ Matrix.Rotation(math.radians(tilt), 4, ax))


def crater(d, r):
    """A raised lip with a dark floor; both follow the curve of the moon, so nothing pokes through."""
    d = Vector(d).normalized()
    if any((d * R - c).length < b + r * 1.4 for c, b in BITES): print("line: crater too close to a break", tuple(d), r)
    M = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    p = lambda rad, h: (rad * r, math.sqrt(R * R - (rad * r) ** 2) + h * (0.6 + r))
    a = i.lathe([p(1.5, -0.06), p(1.18, 0.1), p(1.0, 0.13), p(0.8, 0.02)], color="moon", sides=13, smooth=80)
    b = i.lathe([p(0.9, 0.055), p(0.5, 0.05), (0, p(0, 0.05)[1])], color="moonshade", sides=13, smooth=70)
    a.data.transform(M); b.data.transform(M)


for d, r in (((-1, 0.1, 0.05), 0.42), ((-0.85, 0.1, 0.75), 0.25), ((-0.72, 0.0, -0.55), 0.2), ((-0.75, 0.7, -0.45), 0.32), ((-0.08, 1, 0.1), 0.45),
             ((0.55, 0.9, -0.4), 0.28)):
    crater(d, r)

# Somebody already claimed it
top = Vector((-0.4, 0.45, 1.0)).normalized() * R
i.tube([top * 0.92, top + Vector((-0.12, 0.05, 1.2))], 0.08, color="gold", sides=7, steps=1)
i.plate([(0, 0), (0.45, 0.1), (0.95, -0.05), (0.72, 0.3), (0.98, 0.6), (0.45, 0.74), (0, 0.62)], 0.14, top + Vector((-0.1, 0.05, 0.5)), "coral", rot=(0, -4, -20), bevel=0.04, segments=1)
i.finish()
