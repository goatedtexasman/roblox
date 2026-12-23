"""
Modelling kit for map pieces: the loot kit (../loot/kit.py) without its scaling and centring.
Read STYLE.md first. A piece script looks like this:

    from kit import Piece
    p = Piece("PropCrate", budget=300)
    p.box((4, 4, 4), (0, 0, 2), "wood", bevel=0.3, segments=1)
    p.hull("box", (4, 4, 4), (0, 0, 2), color="wood")
    p.finish()

Shapes: box, ball, cyl, lathe, tube, torus, plate, eyes, mirror, add. See ../loot/kit.py.
Colour variants: loop over them and make one Piece per colour, all in one file.
"""
import importlib.util, json, math, os
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("lootkit", os.path.join(HERE, "../loot/kit.py"))
loot = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(loot)
PALETTE, NAMES, GRID = loot.PALETTE, loot.NAMES, loot.GRID
rgb, linear, material, _bsdf = loot.rgb, loot.linear, loot.material, loot._bsdf
FAST = os.environ.get("NORENDER") == "1"


def to_game(v):
    """Author point -> Roblox point."""
    return [round(float(c), 4) for c in (-v[0], v[2], v[1])]


class Piece(loot.Item):
    def __init__(self, id, budget=1000, meshes=2):
        super().__init__(id)
        self.budget, self.max_meshes, self.hulls, self.culls = budget, meshes, [], []

    def hull(self, kind, size, at, color="grey", turn=0, ghost=False):
        """Hidden shape players bump into. kind "box": size (x, y, z). "cyl" (upright): (diameter, height).
        "ball": diameter. at = centre. turn = degrees around Z. ghost=True: no collision at all, only
        drawn when the models are missing."""
        if kind == "cyl": size = (size[0], size[0], size[1])
        if kind == "ball": size = (size,) * 3
        self.hulls.append({"kind": kind, "size": [size[0], size[2], size[1]], "at": to_game(at),
                           "turn": turn, "color": PALETTE[color], "ghost": ghost})

    def cull(self, test):
        """test(centre, normal) -> True for faces to delete, e.g. p.cull(lambda c, n: n.z < -0.9 and c.z < 0.05)"""
        self.culls.append(test)

    def spin(self, count, *objs):
        """Copies of pieces turned around the origin's Z axis, count in total."""
        out = []
        for k in range(1, count):
            for o in objs:
                c = o.copy(); c.data = o.data
                bpy.context.scene.collection.objects.link(c)
                c.matrix_basis = Matrix.Rotation(2 * math.pi * k / count, 4, "Z") @ o.matrix_basis
                self.pieces.append(c); out.append(c)
        return out

    def finish(self):
        only = os.environ.get("ONLY")
        if only and self.id not in only.split(","): return
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get(); baked = []
        for o in self.pieces:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            m = o.matrix_basis
            me.transform(m)
            if m.determinant() < 0: me.flip_normals()
            baked.append((o["kind"], o["color"], o["smooth"], o["shade"], me))
        pts = np.array([v.co for b in baked for v in b[4].vertices]); lo, hi = pts.min(0), pts.max(0)
        groups = {}
        for kind, color, smooth, shade, me in baked:
            me.polygons.foreach_set("use_smooth", [smooth > 0] * len(me.polygons))
            if smooth: me.set_sharp_from_angle(angle=math.radians(smooth))
            while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
            uv = me.uv_layers.new(name="UVMap").data
            k = NAMES.index(color); cx, cy = k % GRID, k // GRID
            zs = [v.co.z for v in me.vertices]; a, b = min(zs), max(zs)
            thin = min(1, (b - a) / 0.6)        # paint-thin pieces stay one colour
            for loop in me.loops:
                z = me.vertices[loop.vertex_index].co.z
                t = 0.65 * (z - a) / max(b - a, 1e-4) + 0.35 * (z - lo[2]) / max(hi[2] - lo[2], 1e-4)
                t = 0.6 + (t - 0.6) * thin if shade else 0.6
                uv[loop.index].uv = ((cx + 0.5) / GRID, (cy + 0.08 + 0.84 * min(max(t, 0), 1)) / GRID)
            if self.culls:
                bm = bmesh.new(); bm.from_mesh(me)
                dead = [f for f in bm.faces if any(t(f.calc_center_median(), f.normal) for t in self.culls)]
                bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(me); bm.free()
            if not me.polygons: continue
            me.materials.clear(); me.materials.append(material(kind, color))
            groups.setdefault((kind, color if kind != "body" else ""), []).append(me)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        turn = Matrix.Rotation(math.pi, 4, "Z")
        out, info = [], {"id": self.id, "min": to_game((hi[0], lo[1], lo[2])), "max": to_game((lo[0], hi[1], hi[2])),
                         "hulls": self.hulls, "meshes": []}
        for (kind, color), meshes in sorted(groups.items()):
            parts = [bpy.data.objects.new("p", me) for me in meshes]
            for p in parts: bpy.context.scene.collection.objects.link(p)
            bpy.ops.object.select_all(action="DESELECT")
            for p in parts: p.select_set(True)
            bpy.context.view_layer.objects.active = parts[0]
            if len(parts) > 1: bpy.ops.object.join()
            obj = bpy.context.view_layer.objects.active
            obj.name = obj.data.name = self.id if kind == "body" else f"{self.id}_{kind}_{color}"
            wn = obj.modifiers.new("Normals", "WEIGHTED_NORMAL"); wn.keep_sharp = True
            tri = obj.modifiers.new("Tri", "TRIANGULATE")
            for m in (wn, tri): bpy.ops.object.modifier_apply(modifier=m.name)
            co = np.array([v.co for v in obj.data.vertices]); a, b = co.min(0), co.max(0)
            info["meshes"].append({"name": obj.name, "kind": kind, "color": PALETTE.get(color),
                                   "triangles": len(obj.data.polygons), "offset": to_game((a + b) / 2),
                                   "size": [round(float(b[0] - a[0]), 4), round(float(b[2] - a[2]), 4), round(float(b[1] - a[1]), 4)]})
            out.append(obj)
        tris = info["triangles"] = sum(m["triangles"] for m in info["meshes"])
        info["problems"] = ([f"{tris} triangles, budget {self.budget}"] if tris > self.budget else []) + \
                           ([f"{len(out)} meshes, limit {self.max_meshes}"] if len(out) > self.max_meshes else [])
        if not FAST: self._sheet(lo, hi)
        for o in out: o.data.transform(turn)     # front to Roblox -Z once exported
        bpy.ops.object.select_all(action="DESELECT")
        for o in out: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "models", self.id + ".glb"), export_format="GLB",
                                  use_selection=True, export_apply=True, export_yup=True)
        for o in out: o.data.transform(turn)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "blend", self.id + ".blend"), compress=True)
        with open(os.path.join(HERE, "models", self.id + ".json"), "w") as f: json.dump(info, f, indent=1)
        print("REPORT", self.id, "author min", np.round(lo, 2).tolist(), "max", np.round(hi, 2).tolist(), "triangles", tris,
              "meshes", len(out), "PROBLEMS" if info["problems"] else "ok", info["problems"] or "")

    def _sheet(self, lo, hi):
        """renders/<Id>.png: big 3/4 view, front, back from above, from below, and from far away."""
        sc = bpy.context.scene
        # Workbench: about ten times faster than EEVEE, and enough to judge shape and colour
        sc.render.engine = "BLENDER_WORKBENCH"; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = 0.6
        sh = sc.display.shading
        sh.light, sh.color_type, sh.show_shadows, sh.shadow_intensity = "STUDIO", "TEXTURE", True, 0.35
        sh.show_backface_culling = True     # Roblox draws no back faces, so holes must show here
        sh.show_cavity, sh.cavity_type, sh.show_specular_highlight = True, "WORLD", False
        sc.display.render_aa = "FXAA"; sc.display.light_direction = (-0.45, 0.65, 0.6)
        world = bpy.data.worlds.new("w"); sc.world = world; world.color = (0.36, 0.56, 0.82)
        for m in bpy.data.materials:
            if m.name.startswith("glow_"): m.diffuse_color = linear(rgb(m.name[5:])) + [1]
        extra = []
        # A player for scale, front left of the piece
        gm = bpy.data.materials.new("man"); gm.diffuse_color = (0.25, 0.25, 0.28, 1)
        for size, at in (((2, 1, 2), (0, 0, 3)), ((2, 1, 2), (0, 0, 1)), ((1.2, 1.2, 1.2), (0, 0, 4.6))):
            bpy.ops.mesh.primitive_cube_add(size=1, location=(lo[0] - 2.2 + at[0], lo[1] + at[1], max(lo[2], min(0, hi[2])) + at[2]))
            bpy.context.object.scale = size; bpy.context.object.data.materials.append(gm); extra.append(bpy.context.object)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); extra.append(cam)
        sc.camera = cam; cam.data.lens = 50; cam.data.clip_end = 5000
        mid = Vector((lo + hi) / 2); reach = max(float(np.linalg.norm(hi - lo)) / 2, 3.5)
        tmp = os.path.join(bpy.app.tempdir or HERE, self.id + "_view.png")
        sc.render.filepath = tmp; sc.render.image_settings.file_format = "PNG"

        def shot(yaw, pitch, k, px):
            a, b = math.radians(yaw), math.radians(pitch); r = reach * k
            cam.location = mid + Vector((r * math.sin(a) * math.cos(b), -r * math.cos(a) * math.cos(b), r * math.sin(b)))
            cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.resolution_x = sc.render.resolution_y = px
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(tmp, check_existing=False)
            arr = np.array(img.pixels[:], np.float32).reshape(px, px, 4); bpy.data.images.remove(img); return arr

        big = shot(-32, 20, 2.9, 760)
        sheet = np.hstack([big, np.vstack([shot(150, 35, 2.9, 380), shot(0, 6, 2.9, 380)]),
                           np.vstack([shot(20, 12, 12, 380), shot(-30, -30, 2.9, 380)])]).astype(np.float32)
        img = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0]); img.pixels.foreach_set(sheet.ravel())
        img.filepath_raw = os.path.join(HERE, "renders", self.id + ".png"); img.file_format = "PNG"; img.save()
        bpy.data.images.remove(img)
        for o in extra: bpy.data.objects.remove(o)
