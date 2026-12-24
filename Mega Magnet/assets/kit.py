"""
Modelling kit for Mega Magnet. See README.md.

Author space: 1 unit = 1 stud, Z up, the FRONT faces -Y. The origin is the point the game moves
(Rig.luau: `heli` or `magnet`), so model at real size around it. Exports face -Z in Roblox.

Every piece goes in a group, and each group becomes one mesh:
  body    fixed colours, shading baked into <Id>.png
  paint   the panels the paint vendor recolours. Its texture is see-through where the MeshPart's
          Color should show, so one texture works with every paint
  glass   see-through, no texture
  others  moving parts (rotor, tailrotor): same texture as body, with their own pivot
"""
import json, math, os, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
TEXTURE = 1024
PALETTE = {
    "white": "FFFFFF", "orange": "EE7B2D",
    "steel": "A3ADB8", "lightsteel": "CBD2D8", "iron": "5C6068", "darkiron": "383B44", "black": "24252C",
    "rust": "B8612F", "darkrust": "6E3D27", "copper": "D9803F", "wood": "C08A50", "darkwood": "8A5A33",
    "tape": "B9BEC2", "yellow": "F7C531", "red": "D2403A", "cream": "FFEFC4", "teal": "3FA79B",
    "canvas": "8D8F62", "rope": "D8BC86", "blue": "3F78B8", "glass": "BFE6F2",
}


def rgb(h):
    h = PALETTE.get(h, h)
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def linear(c):
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


class Item:
    def __init__(self, id, max_triangles=10000):
        self.id, self.max, self.pieces, self.group, self.pivots = id, max_triangles, [], "body", {}
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)

    def begin(self, group, pivot=(0, 0, 0)):
        """Pieces made after this go in `group`. pivot: where a moving part turns, from the origin."""
        self.group = group
        self.pivots[group] = Vector(pivot)

    def add(self, obj, color, bevel=0, segments=1, smooth=40, shade=True, group=None):
        if color not in PALETTE and len(color) != 6: raise ValueError(f"no colour {color}")
        if obj.name not in bpy.context.scene.collection.all_objects:
            bpy.context.scene.collection.objects.link(obj)
        if bevel:
            m = obj.modifiers.new("Bevel", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = bevel, segments, "ANGLE", math.radians(35)
        obj["color"], obj["shade"], obj["smooth"], obj["group"] = color, shade, smooth, group or self.group
        self.pieces.append(obj)
        return obj

    def _mesh(self, bm, at, rot, scale, **kw):
        color = kw.pop("color")
        me = bpy.data.meshes.new("piece")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        obj = bpy.data.objects.new("piece", me)
        me.transform(Matrix.Diagonal((*scale, 1)))   # baked in so bevels stay even
        obj.location = at
        obj.rotation_euler = Euler([math.radians(a) for a in rot])
        return self.add(obj, color, **kw)

    def bar(self, a, b, r, color="iron", sides=8, **kw):
        """Straight pipe from a to b."""
        a, b = Vector(a), Vector(b); d = b - a
        o = self.cyl(r, d.length, (a + b) / 2, color, sides=sides, **{"bevel": 0, **kw})
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        return o

    def dome(self, r, at, color="glass", low=-0.3, back=0.9, across=18, up=9, **kw):
        """Open bubble: the part of an ellipsoid (radii r) above `low` and in front of `back`, both as -1..1."""
        bm = bmesh.new(); rows = []
        half = math.acos(-back)   # how far round from the nose
        top = math.pi / 2 - 0.02
        for j in range(up + 1):
            e = math.asin(low) + (top - math.asin(low)) * j / up
            row = []
            for k in range(across + 1):
                a = -half + 2 * half * k / across
                y = min(-math.cos(a) * math.cos(e), back)
                row.append(bm.verts.new((math.sin(a) * math.cos(e) * r[0], y * r[1], math.sin(e) * r[2])))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for k in range(across): bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
        # normals must point out: an open surface has no inside for recalc to go by
        o = self._mesh(bm, at, (0, 0, 0), (1, 1, 1), color=color, **{"smooth": 80, **kw})
        if sum((p.normal.dot(p.center) for p in o.data.polygons)) < 0: o.data.flip_normals()
        return o

    def loft(self, rings, color="white", sides=32, power=2.6, dent=0, closed=True, **kw):
        """Skin over oval rings [(z, half width, half length, centre y), ...]. power 2 = ellipse, more = boxier.
        dent: how far the surface wobbles, in studs."""
        bm = bmesh.new(); loops = []
        for z, rx, ry, cy in rings:
            loop = []
            for k in range(sides):
                a = 2 * math.pi * k / sides; c, s = math.cos(a), math.sin(a)
                p = Vector((math.copysign(abs(c) ** (2 / power), c) * rx, math.copysign(abs(s) ** (2 / power), s) * ry + cy, z))
                if dent: p += Vector((c, s, 0.3)) * dent * noise.noise(p * 0.55 + Vector((3, 7, 1)))
                loop.append(bm.verts.new(p))
            loops.append(loop)
        for a, b in zip(loops, loops[1:]):
            for k in range(sides): bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        if closed: bm.faces.new(loops[0]); bm.faces.new(loops[-1])
        return self._mesh(bm, (0, 0, 0), (0, 0, 0), (1, 1, 1), color=color, **{"smooth": 45, **kw})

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
    def _join(self):
        dg = bpy.context.evaluated_depsgraph_get(); groups = {}
        for o in self.pieces:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            m = o.matrix_basis
            me.transform(m)
            if m.determinant() < 0: me.flip_normals()
            me.polygons.foreach_set("use_smooth", [o["smooth"] > 0] * len(me.polygons))
            if o["smooth"]: me.set_sharp_from_angle(angle=math.radians(o["smooth"]))
            zs = [v.co.z for v in me.vertices]; lo, hi = min(zs), max(zs)
            base = np.array([1, 1, 1] if o["group"] == "paint" else rgb(o["color"]))
            at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            for v in me.vertices:   # a little lighter toward the top of each piece
                t = (v.co.z - lo) / max(hi - lo, 1e-4) if o["shade"] else 0.7
                at.data[v.index].color = (*linear(np.clip(base * (0.80 + 0.22 * t), 0, 1)), 1)
            me.materials.clear()
            groups.setdefault(o["group"], []).append(me)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        out = {}
        for g, meshes in groups.items():
            bpy.ops.object.select_all(action="DESELECT")
            parts = [bpy.data.objects.new("p", me) for me in meshes]
            for p in parts: bpy.context.scene.collection.objects.link(p); p.select_set(True)
            bpy.context.view_layer.objects.active = parts[0]
            if len(parts) > 1: bpy.ops.object.join()
            obj = bpy.context.view_layer.objects.active
            obj.name = obj.data.name = self.id if g == "body" else f"{self.id}_{g}"
            for mod in ("WEIGHTED_NORMAL", "TRIANGULATE"):
                m = obj.modifiers.new(mod, mod)
                if mod == "WEIGHTED_NORMAL": m.keep_sharp = True
                bpy.ops.object.modifier_apply(modifier=m.name)
            out[g] = obj
        return out

    def _unwrap(self, objs):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
            o.data.uv_layers.new(name="UVMap"); o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003, area_weight=0.3)
        bpy.ops.object.mode_set(mode="OBJECT")

    def _bake(self, objs, mode):
        """Bake colour x soft shadow ("color"), or shade and a rust mask ("mask"), into one image."""
        img = bpy.data.images.new(mode, TEXTURE, TEXTURE, float_buffer=True)
        mat = bpy.data.materials.new("bake"); mat.use_nodes = True
        t = mat.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
        out, em = N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission"); L(em.outputs[0], out.inputs[0])
        col = N("ShaderNodeVertexColor"); col.layer_name = "Col"
        ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = 1.6
        soft = N("ShaderNodeMapRange"); soft.inputs[3].default_value = 0.16; L(ao.outputs["AO"], soft.inputs[0])
        geo, nz = N("ShaderNodeNewGeometry"), N("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 0.55; nz.inputs["Detail"].default_value = 3; L(geo.outputs["Position"], nz.inputs["Vector"])
        blot = N("ShaderNodeMapRange"); blot.interpolation_type = "SMOOTHSTEP"; L(nz.outputs[0], blot.inputs[0])
        mul = N("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; L(col.outputs[0], mul.inputs[0]); L(soft.outputs[0], mul.inputs[1])
        if mode == "color":
            blot.inputs[1].default_value, blot.inputs[2].default_value, blot.inputs[3].default_value = 0.35, 0.6, 0.72
            m2 = N("ShaderNodeVectorMath"); m2.operation = "MULTIPLY"; L(mul.outputs[0], m2.inputs[0]); L(blot.outputs[0], m2.inputs[1])
            L(m2.outputs[0], em.inputs[0])
        else:
            blot.inputs[1].default_value, blot.inputs[2].default_value = 0.545, 0.575   # crisp cartoon edges
            sep, join = N("ShaderNodeSeparateColor"), N("ShaderNodeCombineColor")
            L(mul.outputs[0], sep.inputs[0]); L(sep.outputs[0], join.inputs[0]); L(blot.outputs[0], join.inputs[1]); L(nz.outputs[0], join.inputs[2])
            L(join.outputs[0], em.inputs[0])
        tex = N("ShaderNodeTexImage"); tex.image = img; t.nodes.active = tex
        s = bpy.context.scene
        s.render.engine = "CYCLES"; s.cycles.samples = 16; s.cycles.use_denoising = False
        for i, o in enumerate(objs):
            o.data.materials.clear(); o.data.materials.append(mat)
            bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
            s.render.bake.margin = 6
            bpy.ops.object.bake(type="EMIT", use_clear=i == 0)
        px = np.empty(TEXTURE * TEXTURE * 4, np.float32); img.pixels.foreach_get(px)
        px = px.reshape(TEXTURE, TEXTURE, 4)
        px[..., :3] = np.where(px[..., :3] <= 0.0031308, px[..., :3] * 12.92, 1.055 * np.maximum(px[..., :3], 1e-6) ** (1 / 2.4) - 0.055)
        bpy.data.materials.remove(mat)
        return np.clip(px, 0, 1)

    def _save(self, px, name):
        img = bpy.data.images.new(name, TEXTURE, TEXTURE, alpha=True); img.alpha_mode = "CHANNEL_PACKED"
        img.pixels.foreach_set(px.astype(np.float32).ravel())
        img.filepath_raw = os.path.join(HERE, "models", name + ".png"); img.file_format = "PNG"; img.save(); img.pack()
        return img

    def finish(self, paint=(140, 95, 70), factory=None):
        """factory: colour a helicopter wears before its first paint job, instead of rust over bare paint."""
        for d in ("models", "blend"): os.makedirs(os.path.join(HERE, d), exist_ok=True)
        out = self._join()
        if bpy.context.scene.world is None: bpy.context.scene.world = bpy.data.worlds.new("World")
        moving = [g for g in out if g not in ("body", "paint", "glass")]
        solid = [out["body"]] + [out[g] for g in moving]
        # moving parts must not leave a shadow on the body, nor glass on anything
        for g in moving + ["glass"]:
            if g in out: out[g].hide_render = True
        self._unwrap(solid)
        if "paint" in out: self._unwrap([out["paint"]])
        for g in moving: out[g].hide_render = False; out[g].location.z += 100 + 50 * moving.index(g)
        bpy.context.view_layer.update()
        body = self._bake(solid, "color")
        for g in moving: out[g].location.z = 0
        body[..., 3] = 1
        textures = {"body": self._save(body, self.id)}
        if "paint" in out:
            m = self._bake([out["paint"]], "mask")
            shade = m[..., :1]
            for kind, amount in (("rusty", 1), ("clean", 0)):
                rust = m[..., 1:2] * amount
                core = np.clip((m[..., 2:3] - 0.80) / 0.02, 0, 1)
                spot = (np.array(rgb("C46A35")) * (1 - core) + np.array(rgb("7A4128")) * core) * shade
                dark = np.clip(1 - shade, 0, 1)
                alpha = rust + (1 - rust) * dark
                if factory and kind == "rusty":   # opaque, so the paint's Color never shows
                    px = np.concatenate([np.array(rgb(factory)) * shade, np.ones_like(shade)], -1)
                    alpha = px[..., 3:]
                else: px = np.concatenate([spot * rust / np.maximum(alpha, 1e-4), alpha], -1)
                self._save(px, f"{self.id}_paint_{kind}")
                if kind == "rusty":
                    flat = np.array(paint) / 255 * (1 - alpha) + px[..., :3] * alpha
                    textures["paint"] = self._flat(flat)
        report = {"id": self.id, "meshes": []}
        for g, o in out.items():
            mat = bpy.data.materials.new(g); mat.use_nodes = True
            b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = 0.6
            if g == "glass":
                b.inputs["Base Color"].default_value = (*linear(rgb("glass")), 1); b.inputs["Alpha"].default_value = 0.35
                b.inputs["Roughness"].default_value = 0.1
            else:
                t = mat.node_tree.nodes.new("ShaderNodeTexImage"); t.image = textures["paint" if g == "paint" else "body"]
                mat.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
            o.data.materials.clear(); o.data.materials.append(mat); o.hide_render = False
            pts = np.array([v.co for v in o.data.vertices]); lo, hi = pts.min(0), pts.max(0); c = (lo + hi) / 2
            r = lambda v: [round(float(x), 3) for x in v]
            # Roblox axes: X flips with the half turn, author Z is Roblox Y, author -Y is Roblox -Z
            flip = lambda v: r((-v[0], v[2], v[1]))
            row = {"name": o.name, "group": g, "size": r(np.array([hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1]])),
                   "offset": flip(c), "triangles": len(o.data.polygons)}
            if g in moving: row["pivot"] = flip(self.pivots[g])
            report["meshes"].append(row)
        report["triangles"] = sum(m["triangles"] for m in report["meshes"])
        report["problems"] = [f"{report['triangles']} triangles, limit {self.max}"] if report["triangles"] > self.max else []
        json.dump(report, open(os.path.join(HERE, "models", self.id + ".json"), "w"), indent=1)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "blend", self.id + ".blend"), compress=True)
        turn = Matrix.Rotation(math.pi, 4, "Z")
        for o in out.values(): o.data.transform(turn)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "models", self.id + ".glb"), export_format="GLB",
                                  use_selection=True, export_yup=True, export_vertex_color="NONE")
        print(json.dumps(report))

    def _flat(self, px):
        img = bpy.data.images.new("preview", TEXTURE, TEXTURE)
        img.pixels.foreach_set(np.concatenate([px, np.ones_like(px[..., :1])], -1).astype(np.float32).ravel()); img.pack()
        return img
