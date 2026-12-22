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


# The cloud IS the pet: a wide puffy head on a little puffy sitting body
puffs([(0, 0, 1.5, 1.08), (-1.3, 0.05, 1.12, 0.74), (1.36, 0.05, 1.16, 0.78), (-0.72, 0.1, 1.95, 0.76),
       (0.42, 0.12, 2.3, 0.88), (1.08, 0.12, 1.85, 0.6), (0.6, 0.6, 1.3, 0.75), (-0.6, 0.6, 1.3, 0.75)], "storm", 590)
puffs([(0, 0.1, 0.0, 0.8), (-0.5, 0.15, -0.36, 0.5), (0.5, 0.15, -0.36, 0.5), (0, 0.55, -0.35, 0.5)], "darkstorm", 170)
for s in (-1, 1):
    i.ball((0.66, 0.8, 0.48), (s * 0.48, -0.5, -0.62), "storm", detail=2)

# Collar and a name tag with a bolt on it
i.torus(0.86, 0.17, (0, 0.05, 0.46), "red", rot=(6, 0, 0), sides=16, ring=6)
i.cyl(0.36, 0.16, (0, -0.98, 0.08), "gold", rot=(78, 0, 0), sides=14, bevel=0.04, segments=1)

BOLT = [(-0.12, 1.0), (0.5, 1.0), (0.2, 0.32), (0.62, 0.32), (-0.32, -1.0), (-0.06, -0.1), (-0.5, -0.1)]


def bolt(k, at, rot, depth, bevel=0.05):
    return i.plate([(x * k, z * k) for x, z in BOLT], depth, at, "yellow", rot, bevel=bevel, segments=1, glow=True, smooth=0)


bolt(0.24, (0, -1.09, 0.06), (-12, 0, 0), 0.1, 0)
# Lightning tail, and a spark for a cowlick
bolt(1.1, (1.42, 0.7, 0.02), (0, 48, -18), 0.34, 0.08)
bolt(0.5, (-0.22, 0.1, 2.88), (0, 12, 0), 0.26, 0)

# Grumpy brows, happy mouth
i.eyes(0.47, -0.97, 1.56, 0.6, look=(0.15, -0.1))
for s in (-1, 1):
    i.tube([(s * 0.16, -1.08, 1.88), (s * 0.48, -1.06, 1.99), (s * 0.84, -0.84, 2.18)], [0.09, 0.13, 0.07], color="charcoal", sides=6, steps=2)
    i.cyl(0.17, 0.2, (s * 0.9, -0.72, 1.16), "pink", rot=(90, 0, s * 38), sides=10, bevel=0)
i.ball((0.62, 0.2, 0.42), (0, -1.0, 1.05), "black", detail=2, shade=False)
i.ball((0.36, 0.2, 0.32), (0.05, -1.06, 0.92), "gum", detail=2)
i.finish()
