"""python render.py out.png view [OldBucket]   views: hero, front, back, side, top, game, magnet, under, paints"""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import HERE, linear, rgb
PAINTS = {"rust": (140, 95, 70), "red": (200, 55, 50), "blue": (60, 140, 220), "green": (90, 120, 70), "black": (40, 40, 45), "gold": (255, 200, 40)}
out, view = sys.argv[1], sys.argv[2]
ID = next((a for a in sys.argv[3:] if not a.startswith("--")), "OldBucket")
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene

def load(id, at=(0, 0, 0), paint="rust", spin=20):
    with bpy.data.libraries.load(os.path.join(HERE, "blend", id + ".blend")) as (a, b): b.objects = a.objects
    info = {m["name"]: m for m in json.load(open(os.path.join(HERE, "models", id + ".json")))["meshes"]}
    for o in b.objects:
        s.collection.objects.link(o); o.location = at
        name = o.name.split(".")[0]
        if name.endswith("_rotor"):   # turn about the pivot, as the game does
            x, z, y = info[name]["pivot"]; p = Vector((-x, y, z)); a = math.radians(spin)
            from mathutils import Matrix
            o.matrix_world = Matrix.Translation(Vector(at) + p) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation(-p)
        if name.endswith("_paint"):
            img = bpy.data.images.load(os.path.join(HERE, "models", f"{name}_{'rusty' if paint == 'rust' else 'clean'}.png"), check_existing=True)
            n = img.size[0]; px = np.empty(n * n * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(n, n, 4)
            flat = np.ones_like(px); flat[..., :3] = np.array(PAINTS[paint]) / 255 * (1 - px[..., 3:]) + px[..., :3] * px[..., 3:]
            new = bpy.data.images.new("p", n, n); new.pixels.foreach_set(flat.ravel()); new.pack()
            o.data = o.data.copy(); m = o.data.materials[0] = o.data.materials[0].copy()
            next(x for x in m.node_tree.nodes if x.type == "TEX_IMAGE").image = new

def rope(a, b):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=0.2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    m = bpy.data.materials.new("rope"); m.diffuse_color = (0.02, 0.02, 0.02, 1); m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1); o.data.materials.append(m)

ground, W, H, lens = -2.9, 1200, 800, 50
if view == "magnet": load("TrashMagnet"); ground = -1.5; eye, aim, W, H = (-8, -13, 8), (0, 0, 1.2), 1000, 800
elif view == "under": load("TrashMagnet"); ground = -40; eye, aim, W, H = (7, -11, -8), (0, 0, 1), 1000, 800
elif view == "game":
    load(ID, (0, 0, 55)); load("TrashMagnet", (6, 4, 30)); rope((0, 0, 52.7), (6, 4, 34.4)); ground = 0; eye, aim = (4, 85, 115), (4, 0, 34)
elif view == "pair":
    load("OldBucket", (-12, 0, 0)); load(ID, (12, 0, 0)); eye, aim, W, H = (-14, -44, 20), (0, 1, 1), 1500, 750
elif view == "paints":
    for k, p in enumerate(PAINTS): load(ID, ((k % 3 - 1) * 17, (k // 3) * 24, 0), p, 90)
    eye, aim, W, H = (-26, -52, 38), (0, 9, 0), 1400, 900
else:
    load(ID)
    eye, aim = {"hero": ((-15, -22, 9), (0, 1.8, 0.6)), "front": ((0, -30, 4), (0, 0, 0.7)), "back": ((16, 28, 12), (0, 3, 0.5)),
                "side": ((-32, 3, 5), (0, 3, 0.6)), "top": ((-6, -10, 32), (0, 3, 0)), "near": ((-9, -14, 5), (0, -1.5, 0.6)), "right": ((14, -20, 6), (0, 2, 0.6))}[view]
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, ground))
g = bpy.data.materials.new("g"); g.use_nodes = True
next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*linear(rgb("8FA0A8" if view != "game" else "8E8468")), 1)
bpy.context.object.data.materials.append(g)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam
cam.location = eye; cam.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; cam.data.clip_end = 2000
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.collection.objects.link(sun)
sun.data.energy = 3.6; sun.data.angle = 0.05; sun.data.color = (1, 0.94, 0.84); sun.rotation_euler = (math.radians(42), 0, math.radians(-40))
if view == "back": sun.rotation_euler = (math.radians(42), 0, math.radians(150))
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.55, 0.7, 0.95, 1)
next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = 0.75
s.view_settings.view_transform = "Standard"
s.render.engine = "CYCLES"; s.cycles.samples = 32; s.cycles.use_denoising = True
k = 0.6 if "--draft" in sys.argv else 1
s.render.resolution_x, s.render.resolution_y = int(W * k), int(H * k)
s.render.filepath = os.path.abspath(out); s.render.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)
