"""All safes together:  blender -b --factory-startup -P lineup.py
Writes models/AllSafes.glb (one upload for the game), models/AllSafes.json (colours and sizes)
and renders/lineup.png (fronts above, backs below). Run it after build.py."""
import json, math, os, re, sys
import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import kit
loot = kit.loot

source = open(os.path.join(HERE, "../../src/shared/Config/Safes.luau"), encoding="utf8").read()
rows = re.findall(r'Id = "(\w+)", Name = "([^"]+)"', source)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
loot.material("body")
safes, info = {}, {}
for id, name in rows:
    path = os.path.join(HERE, "blend", id + ".blend")
    if not os.path.exists(path): print("MISSING", id); continue
    with bpy.data.libraries.load(path) as (src, dst): dst.objects = list(src.objects)
    safes[id] = [o for o in dst.objects if o and o.type == "MESH"]
    for o in safes[id]:
        bpy.context.scene.collection.objects.link(o)
        kind = re.match(rf"{id}_(glow|glass)_(\w+)$", o.name)
        o.data.materials.clear()
        o.data.materials.append(loot.material(kind[1], kind[2]) if kind else loot.material("body"))
        info[o.name] = {"item": id, "kind": kind[1] if kind else "body", "color": loot.PALETTE[kind[2]] if kind else None}

turn = Matrix.Rotation(math.pi, 4, "Z")   # front to -Z in Roblox
meshes = [o for group in safes.values() for o in group]
for o in meshes:
    o.data.transform(turn)
    c = [sum(b[k] for b in o.bound_box) / 8 for k in range(3)]
    d = [max(b[k] for b in o.bound_box) - min(b[k] for b in o.bound_box) for k in range(3)]
    # Roblox puts a MeshPart's origin at the middle of its box: x, y, z in Roblox axes
    info[o.name]["offset"] = [round(c[0], 4), round(c[2], 4), round(-c[1], 4)]
    info[o.name]["size"] = [round(d[0], 4), round(d[2], 4), round(d[1], 4)]
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "models/AllSafes.glb"), export_format="GLB", export_yup=True)
json.dump(info, open(os.path.join(HERE, "models/AllSafes.json"), "w"), indent=1)
for o in meshes: o.data.transform(turn)

# picture
sc = bpy.context.scene
def flat(name, rgb):
    m = bpy.data.materials.new(name); b = loot._bsdf(m)
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = 1; return m
white, stand = flat("text", (1, 1, 1)), flat("stand", (0.25, 0.3, 0.5))
GX, GZ = 8.6, 10
for col, (id, name) in enumerate(rows):
    for row, yaw in enumerate((26, 206)):
        x, z = (col - (len(rows) - 1) / 2) * GX, -row * GZ
        for o in safes.get(id, []):
            c = o if row == 0 else o.copy()
            if row: sc.collection.objects.link(c)
            c.matrix_world = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        bpy.ops.mesh.primitive_cylinder_add(radius=3.9, depth=0.4, location=(x, 0, z - 3.0), vertices=48)
        bpy.context.object.data.materials.append(stand)
        if row == 0:
            cu = bpy.data.curves.new(id, "FONT"); cu.body = name; cu.size = 0.95; cu.align_x = "CENTER"; cu.materials.append(white)
            t = bpy.data.objects.new("t" + id, cu); sc.collection.objects.link(t); t.visible_shadow = False
            t.location = (x, -4.2, z - 4.7); t.rotation_euler = (math.pi / 2, 0, 0)
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = (0.045, 0.055, 0.12, 1)
for energy, rot in ((3.2, (50, 0, -35)), (1.4, (70, 0, 40))):
    d = bpy.data.lights.new("s", "SUN"); d.energy = energy; o = bpy.data.objects.new("s", d)
    o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
W, H = len(rows) * GX + 0.6, 2 * GZ + 0.4
cam.data.type = "ORTHO"; cam.data.ortho_scale = max(W, H); p = math.radians(12); mid = -GZ / 2 - 0.1
cam.location = (0, -80 * math.cos(p), mid + 80 * math.sin(p)); cam.rotation_euler = (math.pi / 2 - p, 0, 0)
try: sc.render.engine = "BLENDER_EEVEE"
except TypeError: sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(W * 40), int(H * 40)
sc.render.filepath = os.path.join(HERE, "renders/lineup.png")
bpy.ops.render.render(write_still=True)
print("LINEUP", len(safes), "safes", len(meshes), "meshes", sum(len(o.data.polygons) for o in meshes), "triangles")
