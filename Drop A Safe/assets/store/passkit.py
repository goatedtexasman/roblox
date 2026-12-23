"""For the game pass icons (scenes/pass_*.py): studded block letters, and a render with a clear background.
Roblox shows pass icons in a circle, 512 x 512 at most, so keep everything inside one."""
import math, os
import bpy
from mathutils import Vector
import artkit


def letters(a, words, at=(0, 0, 0), rot=(0, 0, 0), size=4, color="gold", stud="palegold", edge="darkgold", depth=1.2, pitch=0.5):
    """Artkit's letters, thicker, with toy-brick studs wherever a whole one fits."""
    with a.group(at, rot):
        front = a.text(words, size=size, color=color, edge=edge, depth=depth, finish="gloss").children[0]
        bpy.context.view_layer.update()
        mesh = front.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices for p in mesh.polygons])
        box = [Vector(c) for c in front.bound_box]
        x0, x1 = min(c.x for c in box), max(c.x for c in box); y0, y1 = min(c.y for c in box), max(c.y for c in box)
        r = pitch * 0.3
        solid = lambda x, y: tree.ray_cast(Vector((x, y, 50)), Vector((0, 0, -1)))[0] is not None
        for i in range(int((x1 - x0) / pitch) + 1):
            for j in range(int((y1 - y0) / pitch) + 1):
                x, y = x0 + (i + 0.5) * pitch, y0 + (j + 0.5) * pitch
                if all(solid(x + 1.25 * r * math.cos(t), y + 1.25 * r * math.sin(t)) for t in [k * math.tau / 10 for k in range(10)]):
                    a.cyl(r, 0.22, (x, -depth / 2 - 0.1, y), stud, rot=(90, 0, 0), sides=20, bevel=0.03, finish="gloss")


def bundle(a, at, rot=(0, 0, 0), scale=1):
    """A bundle of notes, bigger and rounder than artkit's."""
    with a.group(at, rot, scale):
        for k in range(4): a.box((4.2, 2.2, 0.27), ((k % 2) * 0.06, 0, k * 0.3 - 0.45), "green" if k % 2 else "darkgreen", bevel=0.05)
        a.box((0.95, 2.3, 1.3), (0, 0, 0), "cream", bevel=0.06)
        a.cyl(0.5, 0.1, (1.35, 0, 0.62), "mint", sides=24); a.cyl(0.5, 0.1, (-1.35, 0, 0.62), "mint", sides=24)


def render(a):
    sc = bpy.context.scene; r = sc.render
    a.sky("white", "cream", 0.55)
    a.heroes = []
    a.sun((42, 0, -28), 3.2, soft=5)
    r.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try: p.compute_device_type = kind; break
        except TypeError: pass
    p.get_devices()
    for d in p.devices: d.use = d.type != "CPU"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "GPU", 32 if artkit.DRAFT else 192, True
    sc.view_settings.view_transform = "Standard"
    r.film_transparent, r.image_settings.file_format, r.image_settings.color_mode = True, "PNG", "RGBA"
    r.resolution_x = r.resolution_y = 512; r.resolution_percentage = 100
    r.filepath = os.path.join(artkit.HERE, "renders" if artkit.DRAFT else "final", a.name + ".png")
    bpy.ops.render.render(write_still=True)
    print("DONE", r.filepath)
