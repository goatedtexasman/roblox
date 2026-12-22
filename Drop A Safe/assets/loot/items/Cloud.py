import math
import bpy, bmesh
from mathutils import Vector, Matrix
from kit import Item

i = Item("Cloud", size=3.8)


def puffs(balls, color, faces, voxel=0.09):
    """Melt balls [(x, y, z, radius)] into one clean skin, so no triangles are hidden inside."""
    bm = bmesh.new()
    for x, y, z, r in balls:
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r, matrix=Matrix.Translation((x, y, z)))
    me = bpy.data.meshes.new("puffs"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("puffs", me)
    bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel
    m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.5; m.iterations = 2
    dg = bpy.context.evaluated_depsgraph_get()
    n = sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = faces / n
    return i.add(o, color, smooth=75)


# Wide storm cloud: big uneven bumps on top, one flat dark belly
puffs([(0, 0, 0.75, 0.98), (-0.72, 0.1, 1.2, 0.8), (0.42, 0.12, 1.5, 0.92), (1.2, 0.08, 0.95, 0.74), (-1.42, 0.05, 0.62, 0.68),
       (1.78, 0.1, 0.45, 0.55), (0.75, -0.25, 0.55, 0.75), (-0.75, -0.25, 0.55, 0.75), (0.6, 0.65, 0.7, 0.72), (-0.6, 0.65, 0.65, 0.72)], "storm", 690)
b = i.ball((3.1, 1.95, 0.75), (0.08, 0.1, -0.12), "darkstorm", detail=2)

# Red collar round the belly with a gold bolt tag: somebody owns this
c = i.torus(1.0, 0.13, color="red", sides=20, ring=5)
c.data.transform(Matrix.Translation((0.06, 0.0, -0.1)) @ Matrix.Rotation(math.radians(5), 4, "X") @ Matrix.Diagonal((1.45, 1.06, 1, 1)))
i.cyl(0.33, 0.15, (0.06, -1.2, -0.36), "gold", rot=(82, 0, 0), sides=14, bevel=0)

BOLT = [(-0.12, 1.0), (0.5, 1.0), (0.2, 0.3), (0.64, 0.3), (-0.3, -1.0), (-0.08, -0.1), (-0.52, -0.1)]


def bolt(k, at, rot, depth, bevel=0.05, flip=1):
    return i.plate([(x * k * flip, z * k) for x, z in BOLT], depth, at, "yellow", rot, bevel=bevel, segments=1, glow=True, smooth=0)


bolt(0.22, (0.07, -1.29, -0.37), (-8, 0, 0), 0.1, 0)
# Three strikes from the belly: they are also its legs
bolt(0.95, (-0.98, -0.2, -0.98), (0, 8, 20), 0.42, 0.07)
bolt(0.95, (1.08, -0.2, -0.98), (0, -8, -20), 0.42, 0.07, flip=-1)
bolt(0.95, (0.05, 0.62, -0.98), (-8, 0, 50), 0.42, 0.07)

# Rain hanging off the belly
for x, y, z in ((-0.35, -0.45, -0.72), (0.5, -0.4, -0.86), (-1.25, 0.45, -0.6), (0.85, 0.6, -0.72)):
    i.lathe([(0, 0.36), (0.08, 0.16), (0.15, -0.04), (0.1, -0.16), (0, -0.2)], (x, y, z), "sky", sides=6, smooth=80)

# Thoroughly fed up
i.eyes(0.46, -0.91, 0.92, 0.62, look=(0.15, -0.15))
for s in (-1, 1):
    i.tube([(s * 0.12, -1.03, 1.16), (s * 0.46, -0.99, 1.3), (s * 0.86, -0.8, 1.52)], [0.1, 0.15, 0.08], color="charcoal", sides=6, steps=2)
i.tube([(-0.3, -0.98, 0.3), (-0.14, -1.0, 0.45), (0.1, -1.0, 0.47), (0.32, -0.98, 0.36)], [0.06, 0.08, 0.08, 0.06], color="black", sides=6, steps=2)
i.finish()
