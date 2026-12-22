import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from kit import Item

i = Item("Moon", size=3.8)
R = 1.75
random.seed(7)
CUT = Vector((0.45, -0.75, 0.55)).normalized()     # the side it was snapped off


def raw(bm):
    me = bpy.data.meshes.new("m"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("m", me); bpy.context.scene.collection.objects.link(o); return o


# Lumpy moon with a jagged bite blown out of it
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=R)
for v in bm.verts:
    n = v.co.normalized(); v.co *= 1 + 0.015 * math.sin(5 * n.x + 2) * math.cos(4 * n.y + 3 * n.z)
moon = raw(bm)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.62)
for v in bm.verts: v.co *= random.uniform(0.8, 1.14)
bmesh.ops.translate(bm, verts=bm.verts, vec=CUT * 1.4)
bite = raw(bm)
m = moon.modifiers.new("b", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = bite; m.solver = "EXACT"
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(moon.evaluated_get(dg))
bpy.data.objects.remove(moon); bpy.data.objects.remove(bite)
# split into crust and broken inside
for inside in (False, True):
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [f for f in bm.faces if (f.calc_center_median().length < R * 0.955 and
            all((abs(v.co.length) < R * 1.03) for v in f.verts) and f.normal.dot(f.calc_center_median().normalized()) < 0.85) != inside]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    i.add(raw(bm), "moonshade" if inside else "moon", smooth=0 if inside else 60)

# Glowing core crystals, bursting out of the break
rot = CUT.to_track_quat("Z", "Y").to_matrix()
for dx, dy, h, r, tilt in ((0, 0, 2.1, 0.46, 0), (0.5, 0.1, 1.6, 0.34, 24), (-0.5, 0.25, 1.65, 0.34, 26), (0.1, -0.5, 1.5, 0.32, 26), (-0.1, 0.55, 1.4, 0.3, 28)):
    d = Vector((dx, dy, 0)); ax = Vector((-dy, dx, 0)) if d.length else Vector((1, 0, 0))
    M = Matrix.Translation(rot @ Vector((dx, dy, -0.45))) @ rot.to_4x4() @ Matrix.Rotation(math.radians(tilt), 4, ax)
    c = i.lathe([(0, 0), (r * 0.8, 0), (r, h * 0.62), (0, h)], color="cyan", sides=6, glow=True, smooth=0)
    c.data.transform(M)


def crater(d, r):
    """A raised lip with a dark floor; both follow the curve of the moon, so nothing pokes through."""
    M = Vector(d).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    p = lambda rad, h: (rad * r, math.sqrt(R * R - (rad * r) ** 2) + h * (0.6 + r))
    a = i.lathe([p(1.5, -0.06), p(1.18, 0.1), p(1.0, 0.13), p(0.8, 0.02)], color="moon", sides=14, smooth=80)
    b = i.lathe([p(0.9, 0.055), p(0.5, 0.05), (0, p(0, 0.05)[1])], color="moonshade", sides=14, smooth=70)
    a.data.transform(M); b.data.transform(M)


for d, r in (((-0.95, -0.42, 0.3), 0.5), ((-0.6, -0.8, -0.45), 0.36), ((-0.55, 0.1, 0.95), 0.34), ((0.5, -0.65, -0.75), 0.3),
             ((-0.75, 0.75, 0.1), 0.42), ((0.35, 0.95, 0.35), 0.56), ((0.95, 0.35, -0.2), 0.42), ((0.1, 0.8, -0.65), 0.3), ((-0.95, -0.05, -0.5), 0.24)):
    crater(d, r)

# Somebody already claimed it
top = Vector((-0.42, 0.42, 1.0)).normalized() * R
i.tube([top * 0.92, top + Vector((-0.12, 0.05, 1.25))], 0.075, color="gold", sides=7, steps=1)
f = i.plate([(0, 0), (0.45, 0.1), (0.95, -0.05), (0.72, 0.3), (0.98, 0.6), (0.45, 0.74), (0, 0.62)], 0.14, top + Vector((-0.1, 0.05, 0.55)), "coral", rot=(0, -4, -20), bevel=0.04, segments=1)
i.finish()
