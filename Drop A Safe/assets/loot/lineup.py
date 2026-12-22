"""Everything together:  blender -b --factory-startup -P lineup.py
Writes models/AllLoot.glb (one upload for the game), models/AllLoot.json (colours and sizes)
and renders/lineup.png (every item by rarity). Run it after build.py."""
import json, math, os, re, sys
import bpy
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import kit

source = open(os.path.join(HERE, "../../src/shared/Config/Loot.luau"), encoding="utf8").read()
rows = re.findall(r'Id = "(\w+)", Name = "([^"]+)", Rarity = "(\w+)"', source)
order = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic", "Secret"]
tint = dict(zip(order, ["D7DCE6", "5FDC64", "469BFF", "B95AFF", "FFB423", "FF415F", "FF78F5"]))

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
kit.material("body")
items, info, missing = {}, {}, []
for id, name, rarity in rows:
    path = os.path.join(HERE, "blend", id + ".blend")
    if not os.path.exists(path): missing.append(id); continue
    with bpy.data.libraries.load(path) as (src, dst): dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o and o.type == "MESH"]
    for o in objs:
        bpy.context.scene.collection.objects.link(o)
        kind = re.match(rf"{id}_(glow|glass)_(\w+)$", o.name)
        o.data.materials.clear()
        o.data.materials.append(kit.material(kind[1], kind[2]) if kind else kit.material("body"))
        info[o.name] = {"item": id, "kind": kind[1] if kind else "body", "color": kit.PALETTE[kind[2]] if kind else None}
    items[id] = objs
if missing: print("MISSING", missing)

turn = Matrix.Rotation(math.pi, 4, "Z")   # front to -Z in Roblox, as in kit.finish
for objs in items.values():
    for o in objs:
        o.data.transform(turn)
        c = [sum(b[k] for b in o.bound_box) / 8 for k in range(3)]
        d = [max(b[k] for b in o.bound_box) - min(b[k] for b in o.bound_box) for k in range(3)]
        # Roblox puts a MeshPart's origin at the middle of its box: x, y, z in Roblox axes
        info[o.name]["offset"] = [round(c[0], 4), round(c[2], 4), round(-c[1], 4)]
        info[o.name]["size"] = [round(d[0], 4), round(d[2], 4), round(d[1], 4)]
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "models/AllLoot.glb"), export_format="GLB", export_yup=True)
json.dump(info, open(os.path.join(HERE, "models/AllLoot.json"), "w"), indent=1)
for objs in items.values():
    for o in objs: o.data.transform(turn)

# picture
sc = bpy.context.scene
lines = [["Common"], ["Uncommon"], ["Rare"], ["Epic"], ["Legendary"], ["Mythic", "Secret"]]
gapx, gapy = 5.6, 6.2
def flat(name, hexv, strength=1):
    m = bpy.data.materials.new(name); b = kit._bsdf(m); h = [int(hexv[i:i+2], 16) / 255 for i in (0, 2, 4)]
    b.inputs["Base Color"].default_value = kit.linear(h) + [1]; b.inputs["Roughness"].default_value = 1; return m
font_mat = flat("text", "FFFFFF")
for r, group in enumerate(lines):
    ids = [(i, n, q) for q in group for i, n, q2 in rows if q2 == q]
    for k, (id, name, rarity) in enumerate(ids):
        x, z = (k - (len(ids) - 1) / 2) * gapx, -r * gapy
        for o in items.get(id, []): o.matrix_world = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(24), 4, "Z")
        bpy.ops.mesh.primitive_cylinder_add(radius=2.45, depth=0.35, location=(x, 0, z - 1.8 - 0.175), vertices=48)
        bpy.context.object.data.materials.append(flat("p" + id, tint[rarity]))
        cu = bpy.data.curves.new(id, "FONT"); cu.body = name; cu.size = 0.52; cu.align_x = "CENTER"; cu.materials.append(font_mat)
        t = bpy.data.objects.new("t" + id, cu); sc.collection.objects.link(t); t.visible_shadow = False
        t.location = (x, -2.7, z - 2.95); t.rotation_euler = (math.pi / 2, 0, 0)
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = (0.045, 0.055, 0.12, 1)
bg.inputs["Strength"].default_value = 1
for energy, rot in ((3.2, (50, 0, -35)), (1.4, (70, 0, 40))):
    d = bpy.data.lights.new("s", "SUN"); d.energy = energy; o = bpy.data.objects.new("s", d)
    o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; W, H = 6 * gapx + 0.6, 6 * gapy + 0.6
cam.data.ortho_scale = max(W, H); p = math.radians(10); mid = -2.5 * gapy - 0.35
cam.location = (0, -80 * math.cos(p), mid + 80 * math.sin(p)); cam.rotation_euler = (math.pi / 2 - p, 0, 0)
try: sc.render.engine = "BLENDER_EEVEE"
except TypeError: sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = int(W * 60), int(H * 60)
sc.render.filepath = os.path.join(HERE, "renders/lineup.png")
bpy.ops.render.render(write_still=True)
print("LINEUP", len(items), "items", sum(len(o.data.polygons) for v in items.values() for o in v), "triangles")
