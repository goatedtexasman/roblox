"""
Shared modelling kit for the loot items. See STYLE.md and README.md.

Author space: Blender axes, 1 unit = 1 stud. Z is up, the FRONT of the item faces -Y,
the item's left hand (as you look at it) is -X. Do not worry about exact scale or centring:
finish() scales the item to `size` studs on its longest side, centres it, puts its lowest
point 1.8 studs under the origin, and turns it so the front is -Z in Roblox.

Colours are names from PALETTE. Every opaque piece shares one palette texture, so an item is
one mesh. Pieces with glow=True become a separate Neon mesh per colour, glass=True a
see-through mesh per colour. Use them sparingly: every colour of glow is one more mesh.
"""
import json, math, os
import bpy, bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))

# name: sRGB hex. 64 at most (8 x 8 cells in palette.png). Append only: order sets the UVs.
PALETTE = {
    "white": "FAFAFF", "cream": "FFF0D2", "lightgrey": "C8CFDB", "grey": "8E95A5",
    "darkgrey": "565C6E", "charcoal": "2F3342", "black": "1B1C26", "steel": "A9BACD",
    "red": "E8383D", "darkred": "A31F33", "coral": "FF6F61", "orange": "FF8424",
    "darkorange": "D85A14", "amber": "FFB02E", "yellow": "FFDC3C", "lemon": "FFF08A",
    "gold": "FFC42B", "darkgold": "C98412", "palegold": "FFE896", "lime": "A6E83A",
    "green": "4FC95A", "darkgreen": "2B8A45", "forest": "1E5B3A", "mint": "8FF0C0",
    "teal": "22B8A8", "cyan": "43DDF5", "sky": "8AD3FF", "blue": "3B82F6",
    "darkblue": "2450B4", "navy": "1D2A5E", "indigo": "4B3FC4", "purple": "9B4DF0",
    "darkpurple": "5B2A9E", "plum": "3A1B5C", "lavender": "CDB4FF", "magenta": "F03CC8",
    "pink": "FF7DB8", "hotpink": "FF3D8B", "blush": "FFC2D6", "rose": "D9517E",
    "skin": "FFCFA3", "skinshade": "EBA673", "tan": "E3B57A", "bread": "D9964A",
    "crust": "A8662E", "brown": "7E4A2A", "darkbrown": "4E2C1E", "wood": "B4743C",
    "terracotta": "CF6A42", "rock": "7D8494", "darkrock": "555A69", "lava": "FF5A1C",
    "moon": "D5DBF5", "moonshade": "9DA6CC", "storm": "6B7392", "darkstorm": "474D6B",
    "ham": "F58C96", "cheese": "FFCB45", "cheeseshade": "E09A22", "lettuce": "79D14C",
    "potato": "C8925A", "potatoshade": "9C6638", "gum": "FF7393", "slime": "8CFF3C",
}
NAMES = list(PALETTE)
CELL, GRID = 64, 8
BOTTOM = 1.8   # studs from the item's origin down to its lowest point


def rgb(name):
    h = PALETTE[name]
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def linear(c):
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def palette_image():
    """One cell per colour, darker and slightly cooler at the bottom, lighter at the top."""
    n = CELL * GRID
    px = np.ones((n, n, 4), np.float32)
    for i, name in enumerate(NAMES):
        base = np.array(rgb(name))
        x, y = (i % GRID) * CELL, (i // GRID) * CELL
        for row in range(CELL):
            t = row / (CELL - 1)
            low, high = base * np.array([0.70, 0.70, 0.80]), base + (1 - base) * 0.16
            c = low + (base - low) * t / 0.55 if t < 0.55 else base + (high - base) * (t - 0.55) / 0.45
            px[y + row, x:x + CELL, :3] = c
    img = bpy.data.images.new("LootPalette", n, n)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(HERE, "palette.png")
    img.file_format = "PNG"
    if not os.path.exists(img.filepath_raw):
        img.save()
    img.pack()
    return img


def _bsdf(mat):
    mat.use_nodes = True
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def material(kind, color=None):
    name = "Palette" if kind == "body" else f"{kind}_{color}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    b = _bsdf(mat)
    b.inputs["Roughness"].default_value = 0.55
    if kind == "body":
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = palette_image()
        mat.node_tree.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    else:
        c = linear(rgb(color)) + [1]
        b.inputs["Base Color"].default_value = c if kind == "glass" else (0, 0, 0, 1)
        if kind == "glow":
            b.inputs["Emission Color"].default_value = c
            b.inputs["Emission Strength"].default_value = 1.0
        else:
            b.inputs["Alpha"].default_value = 0.4
            b.inputs["Roughness"].default_value = 0.1
            mat.surface_render_method = "BLENDED"
    return mat


class Item:
    # assets/safes/kit.py changes these for the safes
    OUT, BOTTOM, MAX_TRIANGLES, VIEW = HERE, BOTTOM, 2000, 8.6   # VIEW: camera distance in the renders

    def __init__(self, id, size=3.7):
        """size: longest side in studs after finish(), 4 at most."""
        self.id, self.size, self.pieces = id, min(size, 4), []
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        material("body")

    # ---- every shape below ends here -------------------------------------------------
    def add(self, obj, color, glow=False, glass=False, bevel=0, segments=2, smooth=40, shade=True):
        """Register any mesh object you made yourself. bevel is in studs. smooth is the angle
        below which edges look round (0 = faceted). shade=False turns off the height gradient."""
        if color not in PALETTE:
            raise ValueError(f"no colour '{color}'. Use one of: {', '.join(NAMES)}")
        if obj.name not in bpy.context.scene.collection.all_objects:
            bpy.context.scene.collection.objects.link(obj)
        if bevel:
            m = obj.modifiers.new("Bevel", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = bevel, segments, "ANGLE", math.radians(35)
        obj["color"], obj["shade"], obj["smooth"] = color, shade, smooth
        obj["kind"] = "glow" if glow else "glass" if glass else "body"
        self.pieces.append(obj)
        return obj

    def _mesh(self, bm, at, rot, scale, **kw):
        color = kw.pop("color")
        me = bpy.data.meshes.new("piece")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        obj = bpy.data.objects.new("piece", me)
        # scale is baked in so bevels stay even
        me.transform(Matrix.Diagonal((*scale, 1)))
        obj.location = at
        obj.rotation_euler = Euler([math.radians(a) for a in rot])
        return self.add(obj, color, **kw)

    # ---- shapes. at = centre, rot = XYZ degrees ---------------------------------------
    def box(self, size, at=(0, 0, 0), color="white", rot=(0, 0, 0), bevel=0.08, taper=1, **kw):
        """taper: scale of the top face (0.7 = narrower top)."""
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            if v.co.z > 0: v.co.x *= taper; v.co.y *= taper
        return self._mesh(bm, at, rot, size, color=color, bevel=bevel, **kw)

    def ball(self, size, at=(0, 0, 0), color="white", rot=(0, 0, 0), detail=3, **kw):
        """size: number or (x, y, z) diameters. detail 1 = 20 triangles (tiny dots), 2 = 80 (small),
        3 = 320 (main shapes), 4 = 1280 (almost never)."""
        s = (size,) * 3 if isinstance(size, (int, float)) else size
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=0.5)
        return self._mesh(bm, at, rot, s, color=color, **{"smooth": 80, **kw})

    def cyl(self, r, h, at=(0, 0, 0), color="white", rot=(0, 0, 0), top=None, sides=20, bevel=0.06, **kw):
        """Stands along Z. top: top radius (0 = cone)."""
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r if top is None else top, depth=h)
        return self._mesh(bm, at, rot, (1, 1, 1), color=color, bevel=bevel, **kw)

    def lathe(self, profile, at=(0, 0, 0), color="white", rot=(0, 0, 0), sides=20, **kw):
        """Spin [(radius, z), ...] around Z: cups, bells, hats, bowls. Radius 0 closes an end."""
        bm = bmesh.new(); rings = []
        for r, z in profile:
            if r <= 1e-5: rings.append([bm.verts.new((0, 0, z))])
            else: rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                                for a in (2 * math.pi * i / sides for i in range(sides))])
        for a, b in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                q = list(dict.fromkeys(q))
                if len(q) > 2: bm.faces.new(q)
        for ring in (rings[0], rings[-1]):
            if len(ring) > 2 and profile[0] != profile[-1]: bm.faces.new(ring)
        return self._mesh(bm, at, rot, (1, 1, 1), color=color, **kw)

    def tube(self, points, radius, at=(0, 0, 0), color="white", rot=(0, 0, 0), sides=10, steps=4, flat=1, **kw):
        """Smooth tube through points. radius: number, or one per point (tails, horns, bananas).
        steps: subdivisions between points. flat < 1 squashes the section."""
        P = [Vector(p) for p in points]
        R = [radius] * len(P) if isinstance(radius, (int, float)) else list(radius)
        path, rad = [], []
        for i in range(len(P) - 1):
            p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            for s in range(steps):
                t = s / steps
                path.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                   + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
                rad.append(R[i] + (R[i + 1] - R[i]) * t)
        path.append(P[-1]); rad.append(R[-1])
        bm = bmesh.new(); rings = []; normal = None
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            if normal is None: normal = d.orthogonal().normalized()
            normal = (normal - d * normal.dot(d)).normalized()
            side = d.cross(normal)
            rr = max(rad[i], 0.004)
            rings.append([bm.verts.new(p + (normal * math.cos(a) + side * math.sin(a) * flat) * rr)
                          for a in (2 * math.pi * k / sides for k in range(sides))])
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        bm.faces.new(rings[0]); bm.faces.new(rings[-1])
        return self._mesh(bm, at, rot, (1, 1, 1), color=color, **{"smooth": 60, **kw})

    def torus(self, R, r, at=(0, 0, 0), color="white", rot=(0, 0, 0), sides=20, ring=8, **kw):
        """Lies flat in XY. R = middle radius, r = thickness radius."""
        prof = [(R + r * math.cos(a), r * math.sin(a)) for a in (2 * math.pi * i / ring for i in range(ring))]
        return self.lathe(prof + [prof[0]], at, color, rot, sides, **{"smooth": 80, **kw})

    def plate(self, outline, depth, at=(0, 0, 0), color="white", rot=(0, 0, 0), bevel=0.05, **kw):
        """Flat shape [(x, z), ...] seen from the front, `depth` thick along Y: bolts, stars, leaves, signs."""
        bm = bmesh.new()
        front = [bm.verts.new((x, -depth / 2, z)) for x, z in outline]
        back = [bm.verts.new((x, depth / 2, z)) for x, z in outline]
        bm.faces.new(front); bm.faces.new(back)
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((front[i], front[j], back[j], back[i]))
        return self._mesh(bm, at, rot, (1, 1, 1), color=color, bevel=bevel, **kw)

    def eyes(self, x, y, z, size=0.5, look=(0, 0), white="white", pupil="black", shine=True):
        """The house-style cartoon eyes: two at +-x, front at y. look shifts the pupils (x, z) by -1..1."""
        for s in (-1, 1):
            self.ball((size, size * 0.5, size * 1.15), (s * x, y, z), white, detail=2, shade=False)
            px, pz = s * x + look[0] * size * 0.18, z + look[1] * size * 0.2
            self.ball((size * 0.55, size * 0.3, size * 0.65), (px, y - size * 0.17, pz), pupil, detail=2, shade=False)
            if shine:
                self.ball(size * 0.2, (px - size * 0.12, y - size * 0.31, pz + size * 0.16), "white", detail=1, shade=False)

    def mirror(self, *objs):
        """Copy pieces to the other side (x -> -x)."""
        out = []
        for o in objs:
            c = o.copy(); c.data = o.data.copy()
            bpy.context.scene.collection.objects.link(c)
            c.matrix_world = Matrix.Diagonal((-1, 1, 1, 1)) @ o.matrix_basis
            self.pieces.append(c); out.append(c)
        return out

    # ---- output ------------------------------------------------------------------------
    def _bake(self):
        dg = bpy.context.evaluated_depsgraph_get(); baked = []
        for o in self.pieces:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            m = o.matrix_basis if o.parent is None else o.matrix_world
            me.transform(m)
            if m.determinant() < 0: me.flip_normals()
            baked.append((o, me))
        pts = np.array([v.co for _, me in baked for v in me.vertices])
        lo, hi = pts.min(0), pts.max(0)
        k = self.size / (hi - lo).max()
        fit = Matrix.Scale(k, 4) @ Matrix.Translation(-Vector((lo + hi) / 2))
        for _, me in baked: me.transform(fit)
        return baked, (hi - lo) * k

    def finish(self):
        baked, dims = self._bake()
        half = dims[2] / 2
        groups = {}
        for o, me in baked:
            kind, color = o["kind"], o["color"]
            me.polygons.foreach_set("use_smooth", [o["smooth"] > 0] * len(me.polygons))
            if o["smooth"]: me.set_sharp_from_angle(angle=math.radians(o["smooth"]))
            while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
            uv = me.uv_layers.new(name="UVMap").data
            i = NAMES.index(color); cx, cy = i % GRID, i // GRID
            zs = [v.co.z for v in me.vertices]; lo, hi = min(zs), max(zs)
            for loop in me.loops:
                z = me.vertices[loop.vertex_index].co.z
                # mostly the height inside the piece, partly the height inside the whole item
                t = 0.65 * (z - lo) / max(hi - lo, 1e-4) + 0.35 * (z + half) / (2 * half) if o["shade"] else 0.6
                uv[loop.index].uv = ((cx + 0.5) / GRID, (cy + 0.08 + 0.84 * min(max(t, 0), 1)) / GRID)
            me.materials.clear(); me.materials.append(material(kind, color))
            groups.setdefault((kind, color if kind != "body" else ""), []).append(me)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        turn = Matrix.Rotation(math.pi, 4, "Z")
        stand = Matrix.Translation((0, 0, half - self.BOTTOM))   # every item stands at the same height
        out, report = [], {"id": self.id, "size": [round(float(d), 2) for d in dims], "meshes": []}
        for (kind, color), meshes in sorted(groups.items()):
            parts = [bpy.data.objects.new("p", me) for me in meshes]
            for p in parts: bpy.context.scene.collection.objects.link(p)
            bpy.ops.object.select_all(action="DESELECT")
            for p in parts: p.select_set(True)
            bpy.context.view_layer.objects.active = parts[0]
            if len(parts) > 1: bpy.ops.object.join()
            obj = bpy.context.view_layer.objects.active
            obj.name = self.id if kind == "body" else f"{self.id}_{kind}_{color}"
            obj.data.name = obj.name
            wn = obj.modifiers.new("Normals", "WEIGHTED_NORMAL"); wn.keep_sharp = True
            tri = obj.modifiers.new("Tri", "TRIANGULATE")
            bpy.ops.object.modifier_apply(modifier=wn.name)
            bpy.ops.object.modifier_apply(modifier=tri.name)
            report["meshes"].append({"name": obj.name, "kind": kind, "color": PALETTE.get(color),
                                     "triangles": len(obj.data.polygons)})
            out.append(obj)
        report["triangles"] = sum(m["triangles"] for m in report["meshes"])
        problems = []
        if report["triangles"] > self.MAX_TRIANGLES: problems.append(f"{report['triangles']} triangles, limit {self.MAX_TRIANGLES}")
        if len(out) > 3: problems.append(f"{len(out)} meshes, limit 3 (too many glow/glass colours)")
        report["problems"] = problems
        self._render(half)
        for o in out: o.data.transform(turn @ stand)
        bpy.ops.object.select_all(action="DESELECT")
        for o in out: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(self.OUT, "models", self.id + ".glb"), export_format="GLB",
                                  use_selection=True, export_apply=True, export_yup=True)
        for o in out: o.data.transform(turn)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.OUT, "blend", self.id + ".blend"), compress=True)
        with open(os.path.join(self.OUT, "models", self.id + ".json"), "w") as f: json.dump(report, f, indent=1)
        print("REPORT", json.dumps(report))

    def _render(self, half):
        sc = bpy.context.scene
        for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
            try: sc.render.engine = e; break
            except TypeError: pass
        sc.view_settings.view_transform = "Standard"
        world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
        bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs["Color"].default_value = (0.42, 0.62, 0.85, 1); bg.inputs["Strength"].default_value = 0.75
        extra = []
        for energy, rot in ((3.0, (48, 0, -35)), (0.9, (60, 0, 130))):
            d = bpy.data.lights.new("sun", "SUN"); d.energy = energy; d.angle = 0.1
            o = bpy.data.objects.new("sun", d); o.rotation_euler = [math.radians(a) for a in rot]
            sc.collection.objects.link(o); extra.append(o)
        bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -half - 0.01))
        floor = bpy.context.object; extra.append(floor)
        fm = bpy.data.materials.new("floor"); fb = _bsdf(fm); fb.inputs["Base Color"].default_value = (0.13, 0.40, 0.09, 1); fb.inputs["Roughness"].default_value = 1; fb.inputs["Specular IOR Level"].default_value = 0
        floor.data.materials.append(fm)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); extra.append(cam)
        sc.camera = cam; cam.data.lens = 60
        tmp = os.path.join(bpy.app.tempdir or self.OUT, self.id + "_view.png")
        sc.render.filepath = tmp; sc.render.image_settings.file_format = "PNG"

        def shot(yaw, pitch, dist, px):
            a, b = math.radians(yaw), math.radians(pitch)
            cam.location = (dist * math.sin(a) * math.cos(b), -dist * math.cos(a) * math.cos(b), dist * math.sin(b))
            cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
            sc.render.resolution_x = sc.render.resolution_y = px
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(tmp, check_existing=False)
            arr = np.array(img.pixels[:], np.float32).reshape(px, px, 4)
            bpy.data.images.remove(img); return arr

        big = shot(-32, 18, self.VIEW, 720)
        small = [shot(0, 8, self.VIEW, 360), shot(150, 22, self.VIEW, 360)]
        far = shot(-20, 12, 60, 360)          # about how big it looks from 60 studs away
        c = 180; zoom = far[c - 60:c + 60, c - 60:c + 60].repeat(3, 0).repeat(3, 1)
        side = shot(90, 10, self.VIEW, 360)
        right = np.vstack([small[1], small[0]])   # rows start at the bottom
        last = np.vstack([zoom, side])
        sheet = np.hstack([big, right, last]).astype(np.float32)
        img = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
        img.pixels.foreach_set(sheet.ravel())
        img.filepath_raw = os.path.join(self.OUT, "renders", self.id + ".png"); img.file_format = "PNG"; img.save()
        bpy.data.images.remove(img)
        for o in extra: bpy.data.objects.remove(o)
