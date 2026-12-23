"""Renders the map described by preview/layout.json (made by preview.js):
  blender -b --factory-startup -P preview.py -- all | overview yard ...  -> preview/<view>.png"""
import json, math, os, sys, time
import bpy, bmesh
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import kit
# Roblox (x, y, z) -> Blender (x, -z, y)
G = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
def at(x, y, z): return G @ Vector((x, y, z))
# name: camera, target, field of view (Roblox studs)
VIEWS = {
    "whole": ((420, 420, 780), (0, 325, 0), 62), "bases": ((-60, 60, -40), (-150, 5, -130), 65),
    "overview": ((330, 330, 420), (0, 130, 0), 60), "arrive": ((8, 9, 138), (0, 34, 30), 75), "yard": ((-26, 14, 100), (6, 9, 60), 70),
    "tower": ((95, 75, 150), (0, 95, 0), 70), "tower2": ((-120, 330, 190), (0, 300, 0), 75), "top": ((70, 660, 95), (0, 630, 0), 70),
    "down": ((34, 330, 34), (0, 0, 60), 75), "base": ((0, 16, 122), (0, 6, 190), 75), "garage": ((-128, 14, 84), (-160, 8, 118), 80),
    "plaza": ((-60, 14, -60), (-95, 4, -20), 75), "floor1": ((-22, 51, 22), (6, 50, -10), 85), "floor2": ((22, 97, 22), (-6, 95, -10), 85),
    "floor3": ((-22, 157, 22), (6, 155, -10), 85), "floor4": ((22, 232, 22), (-6, 230, -10), 85), "floor5": ((-22, 327, 22), (6, 325, -10), 85),
    "floor6": ((22, 447, 22), (-6, 445, -10), 85), "floor7": ((-22, 607, 22), (6, 606, -10), 85), "park": ((20, 12, -190), (90, 10, -140), 75),
}
want = sys.argv[sys.argv.index("--") + 1:]; want = list(VIEWS) if want == ["all"] else want
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
kit.material("body"); meshes, sc = {}, bpy.context.scene
def mesh(name, item):
    if name not in meshes:
        with bpy.data.libraries.load(os.path.join(HERE, "blend", item + ".blend")) as (s, d): d.objects = list(s.objects)
        for o in d.objects:
            if not o or o.type != "MESH": continue
            me = o.data; key = o.name.split(".")[0]
            me.materials.clear(); kind = info[key]["kind"]
            me.materials.append(kit.material("body") if kind == "body" else kit.material(kind, key[len(item) + len(kind) + 2:]))
            # author space -> Roblox axes, middle at 0
            off = Vector(info[key]["offset"])
            me.transform(Matrix.Translation(-off) @ Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
            meshes[key] = me
    return meshes[name]
info = json.load(open(os.path.join(HERE, "models/AllMap.json")))
def basic(shape):
    key = "shape%d" % shape
    if key not in meshes:
        bm = bmesh.new()
        if shape == 1: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.5)
        elif shape == 2: bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=.5, radius2=.5, depth=1, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"))
        else: bmesh.ops.create_cube(bm, size=1)
        meshes[key] = bpy.data.meshes.new(key); bm.to_mesh(meshes[key]); meshes[key].materials.append(None)
    return meshes[key]
def paint(hexv, alpha, glow):
    n = f"c{hexv}{alpha}{glow}"
    if n not in bpy.data.materials:
        m = bpy.data.materials.new(n); b = kit._bsdf(m); c = kit.linear([int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4)]) + [1]
        b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = .7
        if glow: b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = .8
        if alpha: b.inputs["Alpha"].default_value = 1 - alpha; m.surface_render_method = "BLENDED"
    return bpy.data.materials[n]
tris = 0
for p in json.load(open(os.path.join(HERE, "preview/layout.json"))):
    x, y, z, *r = p["cf"]
    m = Matrix(((r[0], r[1], r[2], x), (r[3], r[4], r[5], y), (r[6], r[7], r[8], z), (0, 0, 0, 1)))
    if p["mesh"]:
        i = info[p["mesh"]]; o = bpy.data.objects.new(p["mesh"], mesh(p["mesh"], i["item"]))
        s = [a / max(b, 1e-4) for a, b in zip(p["size"], i["size"])]
    else:
        o = bpy.data.objects.new(p["name"], basic(p["shape"])); s = p["size"]
    tris += sum(len(f.vertices) - 2 for f in o.data.polygons) if p["mesh"] else 0
    sc.collection.objects.link(o); o.matrix_world = G @ m @ Matrix.Diagonal((*s, 1))
    if not p["mesh"]:
        o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = paint(p["color"], p["transparency"], p["material"] == "Neon")
print("TRIANGLES IN THE WHOLE MAP", tris, "objects", len(sc.collection.objects))
for m in bpy.data.materials: m.use_backface_culling = True     # as in Roblox
try: sc.render.engine = "BLENDER_EEVEE"
except TypeError: sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = 8; sc.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = (.42, .62, .88, 1); bg.inputs["Strength"].default_value = .75
d = bpy.data.lights.new("sun", "SUN"); d.energy = 3.2; d.angle = .05; o = bpy.data.objects.new("sun", d); o.rotation_euler = (math.radians(42), 0, math.radians(-30)); sc.collection.objects.link(o)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 6000; cam.data.clip_start = .5
sc.render.resolution_x, sc.render.resolution_y = 1100, 700
for v in want:
    t = time.time(); a, b, fov = VIEWS[v]; cam.location = at(*a); cam.rotation_euler = (at(*b) - at(*a)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(fov)
    sc.render.filepath = os.path.join(HERE, "preview", v + ".png"); bpy.ops.render.render(write_still=True); print("VIEW", v, round(time.time() - t, 1), "s")
