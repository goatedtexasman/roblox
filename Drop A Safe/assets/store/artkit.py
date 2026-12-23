"""
Shared kit for the icon and thumbnail scenes. See README.md.

Built on the loot kit (../loot/kit.py): same shape functions (box, ball, cyl, lathe, tube, torus,
plate, eyes) and colour names. 1 unit = 1 stud, Z up, everything faces -Y, x is screen right
when the camera looks along +Y. Shapes take finish="matte" (default), "gloss", "metal", or
glow=True / glass=True. Pieces made inside `with a.group(at, rot, scale):` move together.
"""
import glob, json, math, os, random, sys
from contextlib import contextmanager
import bpy, bmesh
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
LOOT = os.path.join(os.path.dirname(HERE), "loot")
sys.path.insert(0, LOOT)
import kit  # noqa: E402

DRAFT = "--draft" in sys.argv
kit.PALETTE.update({  # only for these pictures, so the loot palette texture is not touched
    "sand": "F2CF8E", "grass": "6CCB4B", "road": "4A5068", "skyblue": "4DB5FF", "denim": "31549C",
    "rust": "9A5A3A", "rustdark": "5E3A2C", "diamond": "6EE1FF", "void": "5F1EAA", "smoke": "F1EEF7",
    "noob": "F8CC3E",
})
SAFES = {  # body, trim, finish; colours from src/shared/Config/Safes.luau
    "Rusty": ("rust", "rustdark", "matte"), "Steel": ("steel", "darkgrey", "metal"),
    "Gold": ("gold", "darkgold", "metal"), "Diamond": ("diamond", "blue", "gloss"),
    "Lava": ("lava", "charcoal", "gloss"), "Void": ("void", "magenta", "gloss"),
}


def rad(r): return Euler([math.radians(x) for x in r])


class Art(kit.Item):
    def __init__(self, name, width=1920, height=1080, seed=1):
        self.id, self.name, self.w, self.h = name, name, width, height
        self.pieces, self.stack, self.heroes = [], [], []
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        self.rng = random.Random(seed)

    # ---- grouping ---------------------------------------------------------------------
    def _place(self, obj):
        bpy.context.scene.collection.objects.link(obj)
        if self.stack: obj.parent = self.stack[-1]
        return obj

    @contextmanager
    def group(self, at=(0, 0, 0), rot=(0, 0, 0), scale=1, hero=False):
        """hero=True: compose.py can draw an outline around this group."""
        e = self._place(bpy.data.objects.new("group", None))
        e.location, e.rotation_euler, e.scale = at, rad(rot), (scale,) * 3
        if hero: self.heroes.append(e)
        self.stack.append(e)
        try: yield e
        finally: self.stack.pop()

    def material(self, color, finish):
        name = f"{finish}_{color}"
        m = bpy.data.materials.get(name)
        if m: return m
        m = bpy.data.materials.new(name)
        b = kit._bsdf(m); c = kit.linear(kit.rgb(color)) + [1]
        b.inputs["Base Color"].default_value = c
        b.inputs["Roughness"].default_value = {"metal": 0.3, "gloss": 0.18, "glass": 0.08}.get(finish, 0.5)
        if finish == "metal": b.inputs["Metallic"].default_value = 0.75
        if finish == "gloss": b.inputs["Coat Weight"].default_value = 0.6
        if finish == "glow":
            b.inputs["Emission Color"].default_value = c
            b.inputs["Emission Strength"].default_value = 1.6
        if finish == "glass": b.inputs["Alpha"].default_value = 0.35
        return m

    def add(self, obj, color, glow=False, glass=False, bevel=0, segments=3, smooth=40, shade=True, finish="matte"):
        self._place(obj)
        finish = "glow" if glow else "glass" if glass else finish
        obj.data.materials.clear(); obj.data.materials.append(self.material(color, finish))
        if smooth and hasattr(obj.data, "polygons"):
            obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
            obj.data.set_sharp_from_angle(angle=math.radians(smooth))
        if bevel:
            m = obj.modifiers.new("Bevel", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = bevel, segments, "ANGLE", math.radians(35)
            m.harden_normals = True
        self.pieces.append(obj)
        return obj

    def mirror(self, *objs):
        out = []
        for o in objs:
            c = o.copy(); bpy.context.scene.collection.objects.link(c)
            c.parent = o.parent; c.matrix_basis = Matrix.Diagonal((-1, 1, 1, 1)) @ o.matrix_basis
            out.append(c)
        return out

    def finish(self): raise RuntimeError("use render()")

    # ---- things from the game ------------------------------------------------------------
    def _model(self, folder, id, at, rot, scale, low):
        with bpy.data.libraries.load(os.path.join(os.path.dirname(HERE), folder, "blend", id + ".blend")) as (src, dst):
            dst.objects = [n for n in src.objects if n == id or n.startswith(id + "_")]
        with self.group(at, rot, scale) as g:
            for o in dst.objects:
                self._place(o); o.location = (0, 0, low)
                for m in o.data.materials:
                    for n in m.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED": n.inputs["Roughness"].default_value = 0.35
        return g

    def loot(self, id, at=(0, 0, 0), rot=(0, 0, 0), scale=1):
        """A finished loot model (about 3.7 studs), standing on `at`, facing -Y."""
        return self._model("loot", id, at, rot, scale, kit.BOTTOM)

    def game_safe(self, tier="Gold", at=(0, 0, 0), rot=(0, 0, 0), scale=1):
        """The game's own safe (../safes, about 5 studs), closed, standing on `at`, door on -Y. Use this one
        for every closed safe."""
        return self._model("safes", tier, at, rot, scale, 2.8)

    def safe(self, tier="Gold", at=(0, 0, 0), rot=(0, 0, 0), scale=1, open=0, door=True):
        """For open or smashed safes only, since the game models do not open. 5 stud safe standing on `at`, door on -Y. open: door angle, 0 to 150. door=False: blown off
        (make one with safe_door)."""
        body, trim, fin = SAFES[tier]
        with self.group(at, rot, scale) as g:
            with self.group((0, 0, 2.85)):
                self.box((5, 0.5, 5), (0, 2.0, 0), body, bevel=0.2, finish=fin)
                for s in (-1, 1):
                    self.box((0.55, 4.5, 5), (s * 2.225, 0, 0), body, bevel=0.2, finish=fin)
                    self.box((5, 4.5, 0.55), (0, 0, s * 2.225), body, bevel=0.2, finish=fin)
                self.box((4.2, 0.1, 4.2), (0, 1.7, 0), "black", bevel=0)
                for x in (-1, 1):   # chunky trim on the corners, with rivets
                    for z in (-1, 1):
                        self.box((1.15, 1.15, 1.15), (x * 2.1, -1.85, z * 2.1), trim, bevel=0.2, finish=fin)
                        self.box((1.15, 1.15, 1.15), (x * 2.1, 1.85, z * 2.1), trim, bevel=0.2, finish=fin)
                        self.ball(0.34, (x * 2.25, -2.42, z * 2.25), "palegold" if tier == "Gold" else "lightgrey", finish="metal", detail=3)
                        self.box((1.1, 1.1, 0.5), (x * 1.75, z * 1.5, -2.6), trim, bevel=0.12, finish=fin)
                if door:
                    with self.group((-1.9, -2.15, 0), (0, 0, -open)):
                        with self.group((1.9, 0, 0)): self._door(body, trim, fin)
        return g

    def safe_door(self, tier="Gold", at=(0, 0, 0), rot=(0, 0, 0), scale=1):
        """Just the door, centred on `at`, for smashed safes."""
        with self.group(at, rot, scale) as g: self._door(*SAFES[tier])
        return g

    def _door(self, body, trim, fin):
        self.box((3.8, 0.5, 3.8), (0, 0, 0), trim, bevel=0.18, finish=fin)
        self.box((3.2, 0.4, 3.2), (0, -0.2, 0), body, bevel=0.15, finish=fin)
        for z in (-1.1, 1.1): self.cyl(0.24, 0.9, (-1.95, -0.15, z), "lightgrey", finish="metal")
        # dial
        self.cyl(0.95, 0.3, (0.35, -0.45, 0.35), "charcoal", (90, 0, 0), sides=40)
        for k in range(12):
            a = math.tau * k / 12
            self.box((0.07, 0.06, 0.2), (0.35 + 0.76 * math.sin(a), -0.62, 0.35 + 0.76 * math.cos(a)), "white", (0, math.degrees(a), 0), bevel=0)
        self.cyl(0.5, 0.45, (0.35, -0.65, 0.35), "white", (90, 0, 0), sides=24, finish="gloss")
        self.box((0.12, 0.1, 0.4), (0.35, -0.9, 0.45), "red", bevel=0.03)
        # handle
        self.cyl(0.3, 0.5, (-0.95, -0.55, -0.85), "lightgrey", (90, 0, 0), finish="metal")
        self.box((1.5, 0.3, 0.36), (-0.55, -0.8, -0.95), "lightgrey", (0, 14, 0), bevel=0.12, finish="metal")

    def avatar(self, at=(0, 0, 0), rot=(0, 0, 0), scale=1, shirt="red", pants="denim", skin="noob", hair="messy",
               hair_color="darkbrown", face="grin", look=(0, 0), head=(0, 0, 0), arms=((10, 8, 0), (10, 8, 0)),
               legs=((0, 2, 0), (0, 2, 0)), lean=(0, 0, 0), shoes="charcoal", head_scale=1.15, hero=False):
        """Blocky player, 5 to 6 studs tall, feet at `at`. arms and legs are (screen left, screen right), each
        (forward, out, bend) in degrees: forward 0 = hanging, 90 = straight ahead, 180 = straight up.
        lean and head are (x, y, z) rotations. Returns a dict of groups: root, head, hands."""
        parts = {}
        with self.group(at, rot, scale, hero) as root:
            parts["root"] = root
            for side, (f, out, bend) in zip((-1, 1), legs):
                with self.group((side * 0.5, 0, 2.05), (-f, 0, 0)):
                    with self.group((0, 0, 0), (0, -side * out, 0)):
                        self.box((0.97, 0.97, 1.2), (0, 0, -0.52), pants, bevel=0.1)
                        with self.group((0, 0, -1), (bend, 0, 0)):
                            self.box((0.95, 0.95, 0.8), (0, 0, -0.3), pants, bevel=0.1)
                            self.box((1.0, 1.25, 0.4), (0, -0.12, -0.84), shoes, bevel=0.12)
            with self.group((0, 0, 2.05), lean):
                self.box((2, 1, 2), (0, 0, 1), shirt, bevel=0.12)
                parts["hands"] = []
                for side, (f, out, bend) in zip((-1, 1), arms):
                    with self.group((side * 1.5, 0, 1.75), (-f, 0, 0)):
                        with self.group((0, 0, 0), (0, -side * out, 0)):
                            self.box((0.97, 0.97, 1.15), (0, 0, -0.3), shirt, bevel=0.12)
                            with self.group((0, 0, -0.75), (-bend, 0, 0)):
                                self.box((0.93, 0.93, 1.15), (0, 0, -0.42), skin, bevel=0.14)
                                with self.group((0, 0, -1.0)) as hand: parts["hands"].append(hand)
                with self.group((0, 0, 2.0), head, head_scale) as h:
                    parts["head"] = h
                    self.box((1.5, 1.4, 1.35), (0, 0, 0.7), skin, bevel=0.34, segments=6)
                    self._hair(hair, hair_color)
                    self._face(face, look)
        return parts

    def _hair(self, style, c):
        if style in ("messy", "ponytail", "long"):
            self.box((1.66, 1.5, 0.55), (0, 0.08, 1.35), c, bevel=0.22)
            self.box((1.66, 0.6, 1.1), (0, 0.52, 0.95), c, bevel=0.2)
            for x, r in ((-0.5, 25), (-0.05, 8), (0.45, -20)):
                self.box((0.6, 0.5, 0.45), (x, -0.62, 1.32), c, (12, r, 0), bevel=0.14)
        if style == "messy":
            for x, y, r in ((-0.55, 0, 35), (0, 0.1, 5), (0.5, 0.05, -30)):
                self.cyl(0.36, 0.8, (x, y, 1.75), c, (0, -r, 0), top=0.05, sides=8, bevel=0.03)
        if style == "ponytail": self.tube([(0, 0.7, 1.3), (0.1, 1.3, 1.4), (0.2, 1.6, 0.6), (0.1, 1.5, -0.1)], [0.25, 0.4, 0.36, 0.06], color=c)
        if style == "long": self.box((1.75, 0.55, 1.9), (0, 0.6, 0.35), c, bevel=0.22)
        if style == "cap":
            self.lathe([(0.86, 0), (0.86, 0.25), (0.7, 0.55), (0.35, 0.72), (0, 0.76)], (0, 0.05, 1.08), c, sides=28)
            self.box((1.35, 0.95, 0.16), (0, -0.98, 1.16), c, (8, 0, 0), bevel=0.07)
        if style == "beanie":
            self.lathe([(0.88, 0), (0.86, 0.35), (0.7, 0.72), (0.3, 0.95), (0, 0.98)], (0, 0.03, 1.0), c, sides=28)
            self.torus(0.84, 0.17, (0, 0.03, 1.08), "white", sides=28); self.ball(0.5, (0, 0.03, 2.05), "white")

    def _face(self, face, look):
        """grin, scream, shock, smirk, angry, worry, happy"""
        y = -0.7
        big = face in ("scream", "shock", "worry")
        s = 0.5 if big else 0.42
        for side in (-1, 1):
            x = side * 0.34
            if face == "happy":
                self.tube([(x - 0.17, y, 0.8), (x, y - 0.02, 0.96), (x + 0.17, y, 0.8)], 0.055, color="black"); continue
            self.ball((s, 0.16, s * 1.2), (x, y, 0.86), "white", finish="gloss")
            p = 0.42 if big else 0.6
            px, pz = x + look[0] * s * 0.22, 0.86 + look[1] * s * 0.28
            self.ball((s * p, 0.12, s * p * 1.2), (px, y - 0.06, pz), "black", finish="gloss")
            self.ball(s * 0.17, (px - s * 0.08, y - 0.13, pz + s * 0.14), "white", detail=2)
            tilt = {"angry": 22, "smirk": 14 if side > 0 else -6, "scream": -14, "shock": -8, "worry": -22}.get(face, -5) * side
            z = 1.18 if face in ("angry", "smirk") else 1.27
            self.box((0.46, 0.12, 0.12), (x, y - 0.03, z), "darkbrown", (0, -tilt, 0), bevel=0.05)
        def arc(w, up, low, n=12):
            t = [i / n * 2 - 1 for i in range(n + 1)]
            return [(x * w, up * (1 - x * x)) for x in t] + [(x * w, low * (1 - x * x)) for x in reversed(t[1:-1])]
        if face in ("grin", "happy"):
            self.plate(arc(0.42, -0.06, -0.42), 0.1, (0, y, 0.53), "darkred", bevel=0)
            self.plate(arc(0.38, -0.07, -0.2), 0.1, (0, y - 0.03, 0.53), "white", bevel=0)
        elif face in ("scream", "shock"):
            w, h = (0.36, 0.52) if face == "scream" else (0.2, 0.28)
            self.ball((w * 2, 0.14, h), (0, y, 0.34), "darkred", finish="matte")
            if face == "scream":
                self.box((0.42, 0.1, 0.11), (0, y - 0.05, 0.5), "white", bevel=0.03)
                self.ball((0.36, 0.1, 0.18), (0, y - 0.05, 0.18), "coral")
        elif face == "smirk": self.tube([(-0.24, y, 0.38), (0.05, y - 0.02, 0.33), (0.34, y, 0.52)], 0.055, color="black")
        elif face == "angry":
            self.box((0.62, 0.1, 0.26), (0, y, 0.36), "black", bevel=0.05); self.box((0.54, 0.1, 0.17), (0, y - 0.03, 0.36), "white", bevel=0.03)
        elif face == "worry": self.tube([(-0.3, y, 0.36), (-0.1, y, 0.44), (0.1, y, 0.34), (0.3, y, 0.42)], 0.055, color="black")

    def pan(self, at=(0, 0, 0), rot=(0, 0, 0), scale=1):
        """Frying pan. Origin is the grip, the pan points down -Z, flat side to -Y."""
        with self.group(at, rot, scale) as g:
            self.cyl(0.16, 1.5, (0, 0, -0.5), "red", bevel=0.06)
            self.lathe([(0, 0), (1.05, 0), (1.25, 0.38), (1.12, 0.38), (0.95, 0.12), (0, 0.12)], (0, 0.15, -2.35), "charcoal", (90, 0, 0), sides=36, finish="metal")
        return g

    # ---- the real map (../map). Prefer these to tower() and deck(), which are only stand-ins ---------
    def _map_mesh(self, name):
        """Mesh of a map piece in Blender axes, middle at 0, all from AllMap.glb."""
        if not getattr(self, "map_meshes", None):
            MAP = os.path.join(os.path.dirname(HERE), "map", "models")
            self.map_info = json.load(open(os.path.join(MAP, "AllMap.json"))); self.map_meshes = {}
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=os.path.join(MAP, "AllMap.glb"))
            bpy.context.view_layer.update()
            for o in set(bpy.data.objects) - before:
                key = o.name.split(".")[0]
                if o.type == "MESH" and key in self.map_info:
                    me = o.data; me.transform(o.matrix_world)
                    lo = [min(v.co[k] for v in me.vertices) for k in range(3)]; hi = [max(v.co[k] for v in me.vertices) for k in range(3)]
                    me.transform(Matrix.Translation([-(p + q) / 2 for p, q in zip(lo, hi)]))
                    self.map_meshes[key] = me
                    glow = self.map_info[key]["kind"] == "glow"
                    if glow:   # same look as the kit's own glow
                        me.materials.clear(); me.materials.append(self.material(key.split("_glow_")[1], "glow"))
                    for m in me.materials:
                        m.use_backface_culling = False
                        if not glow: kit._bsdf(m).inputs["Roughness"].default_value = 0.45
                bpy.data.objects.remove(o)
        return self.map_meshes[name]

    def piece(self, item, at=(0, 0, 0), rot=(0, 0, 0), scale=1):
        """One map piece by name (see ../map/STYLE.md for sizes and origins), true size, front to -Y:
        CandySlab, IceDecorA, TopSafe, BasePurple, Garage, Taxi, TreePineA, Pedestal..."""
        self._map_mesh("Bench")
        with self.group(at, rot, scale) as g:
            with self.group((0, 0, 0), (0, 0, 180)):          # Roblox front is -Z, which lands on +Y
                for key, i in self.map_info.items():
                    if i["item"] == item:
                        x, y, z = i["offset"]
                        o = self._place(bpy.data.objects.new(key, self._map_mesh(key))); o.location = (x, -z, y)
        return g

    def real_tower(self, themes=("Site", "Candy", "Jungle", "Ice"), gap=30, at=(0, 0, 0), rot=(0, 0, 0), scale=1, decor=True, truss=True, low=0):
        """A shorter tower from the real pieces, 56 wide: one floor per theme (Site, Candy, Jungle, Ice, Disco, Volcano,
        Space), `gap` apart, the last one is the open top. The top of floor n is at z = gap * n. low: first storey to draw."""
        with self.group(at, rot, scale) as g:
            for n, theme in enumerate(themes):
                if n < low: continue
                z, under = gap * (n + 1), themes[n - 1] if n else "Site"
                for k in range(4): self.piece(theme + "Slab", (0, 0, z), (0, 0, 90 * k))
                foot = z - gap; tall = gap - 3
                def fit(e, high): e.scale = (1, 1, tall / high)
                fit(self.piece(under + "Core" if n else "LobbyCore", (0, 0, foot)), 20)
                for k in range(4):
                    x, y = ((25, 25), (-25, 25), (-25, -25), (25, -25))[k]
                    count = max(1, round(tall / 15))
                    for j in range(count): fit(self.piece(under + "Column", (x, y, foot + tall / count * j), (0, 0, 90 * k)), 15 * count)
                    if truss:
                        with self.group((0, 0, foot), (0, 0, 90 * k)): fit(self.piece(under + "Truss", (0, -25, 0)), 30)
                if decor and n < len(themes) - 1:
                    for k in range(4):
                        with self.group((0, 0, z), (0, 0, 90 * k)): self.piece(theme + "Decor" + "AB"[k % 2], (15, -15, 0), (0, 0, 45), min(1, (gap - 5) / 13))
        return g

    def map(self, keep=None, at=(0, 0, 0), rot=(0, 0, 0), scale=1):
        """The whole map as it stands in the game (map-layout.json). Tower in the middle, 56 wide, floor tops at
        z 45, 90, 150, 225, 320, 440, 600; plaza radius 135; bases at radius 190; safe yard on the -Y side.
        keep(name, x, y, z) -> bool picks what to place, in map coordinates; use it to clear a spot or drop
        far things. Words on signs and boards are not included, so face boards away, leave them out or add text(). "Body" parts
        are placeholders for the safes on the yard stands: leave them out and use game_safe()."""
        self._map_mesh("Bench")
        G = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        with self.group(at, rot, scale) as g:
            for p in json.load(open(os.path.join(HERE, "map-layout.json"))):
                x, y, z, *r = p["cf"]; name = p["mesh"] or p["name"]
                if p["name"] in ("LiftBeam",) or (keep and not keep(name, x, -z, y)): continue
                m = G @ Matrix(((*r[0:3], x), (*r[3:6], y), (*r[6:9], z), (0, 0, 0, 1))) @ G.inverted()
                if p["mesh"]:
                    size = self.map_info[name]["size"]
                    s = [a / max(b, 1e-4) for a, b in zip(p["size"], size)]
                    o = self._place(bpy.data.objects.new(name, self._map_mesh(name)))
                    o.matrix_basis = m @ Matrix.Diagonal((s[0], s[2], s[1], 1))
                else:
                    o = self._basic(p); o.matrix_basis = m @ Matrix.Diagonal((p["size"][0], p["size"][2], p["size"][1], 1))
        return g

    def _basic(self, p):
        """Plain Roblox part: unit ball, cylinder (along X) or block in its own colour."""
        bm = bmesh.new()
        if p["shape"] == 1: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=0.5)
        elif p["shape"] == 2: bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.5, radius2=0.5, depth=1, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"))
        else: bmesh.ops.create_cube(bm, size=1)
        me = bpy.data.meshes.new(p["name"]); bm.to_mesh(me); bm.free()
        key = "part_" + p["color"]; kit.PALETTE.setdefault(key, p["color"].upper())
        me.materials.append(self.material(key, "glow" if p["material"] == "Neon" else "glass" if p["transparency"] > 0.3 else "matte"))
        return self._place(bpy.data.objects.new(p["name"], me))

    # ---- places ----------------------------------------------------------------------
    def sky(self, top="skyblue", low="sky", strength=1.0):
        """Two-colour sky, brighter for the light it gives than for the camera."""
        w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
        t = w.node_tree; bg = next(n for n in t.nodes if n.type == "BACKGROUND")
        ramp = t.nodes.new("ShaderNodeValToRGB"); co = t.nodes.new("ShaderNodeTexCoord"); sep = t.nodes.new("ShaderNodeSeparateXYZ")
        t.links.new(co.outputs["Generated"], sep.inputs[0]); t.links.new(sep.outputs["Z"], ramp.inputs[0])
        ramp.color_ramp.elements[0].color = kit.linear(kit.rgb(low)) + [1]
        ramp.color_ramp.elements[1].color = kit.linear(kit.rgb(top)) + [1]; ramp.color_ramp.elements[1].position = 0.55
        t.links.new(ramp.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = strength

    def cloud(self, at, scale=1):
        with self.group(at, scale=scale):
            for x, z, s in ((-3.2, 0, 3), (-1, 0.9, 4.4), (1.6, 0.6, 3.8), (3.8, -0.1, 2.6)):
                self.ball((s * 1.25, s, s), (x, 0, z), "white", detail=4)

    def ground(self, color="grass", z=0, size=1500): self.box((size, size, 1), (0, 0, z - 0.5), color, bevel=0)

    def tower(self, at=(0, 0, 0), rot=(0, 0, 0), floors=4, size=28, gap=22, colors=("orange", "pink", "teal", "purple", "gold")):
        """Open crane-like tower: floors with a hazard edge, gold-capped corner posts, cross braces."""
        with self.group(at, rot) as g:
            for f in range(floors):
                z = gap * (f + 1)
                self.deck((0, 0, z), size, colors[f % len(colors)])
                h = size / 2 - 2
                for x in (-1, 1):
                    for y in (-1, 1): self.box((1.8, 1.8, gap), (x * h, y * h, z - gap / 2 - 0.5), "navy", bevel=0.15)
                L = math.hypot(2 * h, gap); ang = math.degrees(math.atan2(gap, 2 * h))
                for y in (-h, h):
                    for s in (-1, 1): self.box((L, 0.7, 0.7), (0, y, z - gap / 2), "amber", (0, s * ang, 0), bevel=0.08)
        return g

    def deck(self, at, size, color, thick=1.6):
        """One floor, top surface at `at`, black and yellow tape round the edge."""
        with self.group(at) as g:
            self.box((size, size, thick), (0, 0, -thick / 2), color, bevel=0.15)
            n = int(size / 2)
            for i in range(n):
                p = -size / 2 + size * (i + 0.5) / n; c = "yellow" if i % 2 else "black"
                for s in (-1, 1):
                    self.box((size / n, 0.16, thick * 0.7), (p, s * size / 2, -thick / 2), c, bevel=0)
                    self.box((0.16, size / n, thick * 0.7), (s * size / 2, p, -thick / 2), c, bevel=0)
        return g

    # ---- effects ----------------------------------------------------------------------
    def coin(self, at, rot=(90, 0, 0), scale=1):
        with self.group(at, rot, scale):
            self.cyl(0.6, 0.2, (0, 0, 0), "gold", sides=28, finish="metal", bevel=0.05)
            for s in (-1, 1): self.cyl(0.42, 0.06, (0, 0, s * 0.1), "amber", sides=24, finish="metal", bevel=0.02)

    def cash(self, at, rot=(0, 0, 0), scale=1):
        """A bundle of notes."""
        with self.group(at, rot, scale):
            self.box((1.8, 0.95, 0.5), (0, 0, 0), "green", bevel=0.06)
            self.box((0.4, 1.0, 0.55), (0, 0, 0), "cream", bevel=0.03)

    def shards(self, at, n=14, spread=5, colors=("gold", "darkgold"), size=(0.4, 1.2), finish="metal"):
        """Chunks flying outward from a point."""
        for _ in range(n):
            d = Vector([self.rng.gauss(0, 1) for _ in range(3)]).normalized() * spread * self.rng.uniform(0.5, 1)
            s = self.rng.uniform(*size); w = s * self.rng.uniform(0.4, 0.9)
            self.plate([(-s / 2, -w / 2), (s / 2, -w / 3), (s / 4, w / 2)], s * 0.3, Vector(at) + d, self.rng.choice(colors),
                       [self.rng.uniform(0, 360) for _ in range(3)], bevel=0.04, finish=finish)

    def dust(self, at, r=5, n=14, size=2.2, color="smoke"):
        """Ring of cartoon dust puffs on the ground."""
        for k in range(n):
            a = math.tau * k / n + self.rng.uniform(-0.15, 0.15); s = size * self.rng.uniform(0.6, 1.2)
            self.ball(s, (at[0] + r * math.cos(a), at[1] + r * math.sin(a), at[2] + s * 0.3), color, detail=4)

    def speedlines(self, at, n=10, r=3, length=(6, 14), color="white", up=(0, 0, 1)):
        """Streaks behind something moving away from `up`."""
        q = Vector((0, 0, 1)).rotation_difference(Vector(up)).to_euler()
        with self.group(at) as g:
            g.rotation_euler = q
            for k in range(n):
                a = math.tau * k / n + self.rng.uniform(-0.2, 0.2); L = self.rng.uniform(*length)
                self.cyl(0.09, L, (r * math.cos(a), r * math.sin(a), L / 2 + self.rng.uniform(0, 3)), color, top=0.01, sides=8, bevel=0, glow=True)

    def text(self, words, at=(0, 0, 0), rot=(0, 0, 0), size=4, color="yellow", edge="navy", depth=0.5, finish="matte"):
        """Chunky 3D Oswald letters (the game's title font) with a thick darker backing."""
        fonts = sorted(glob.glob(os.path.join(os.environ["LOCALAPPDATA"], "Roblox/Versions/*/content/fonts/Oswald-Bold.ttf")))
        with self.group(at, rot) as g:
            for off, ext, y, c in ((0, depth, 0, color), (size * 0.05, depth * 0.8, depth * 0.7, edge)):
                cu = bpy.data.curves.new("text", "FONT"); cu.body = words; cu.font = bpy.data.fonts.load(fonts[-1], check_existing=True)
                cu.size, cu.extrude, cu.offset, cu.bevel_depth, cu.bevel_resolution = size, ext / 2, off, size * 0.012, 2
                cu.align_x, cu.align_y = "CENTER", "CENTER"
                o = bpy.data.objects.new("text", cu); o.location, o.rotation_euler = (0, y, 0), rad((90, 0, 0))
                self._place(o); cu.materials.append(self.material(c, finish))
        return g

    # ---- camera, light, render ----------------------------------------------------------
    def camera(self, at, target, lens=35, roll=0, blur=None):
        """lens: 18 = wide and dramatic, 50 = calm. blur: f-stop, focused on target (try 0.5 to 2)."""
        c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.scene.collection.objects.link(c)
        c.location = at; d = Vector(target) - Vector(at)
        c.rotation_euler = (d.to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
        c.data.lens, c.data.clip_end = lens, 5000
        if blur: c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, d.length, blur
        bpy.context.scene.camera = c

    def sun(self, rot=(48, 0, -35), energy=4, color=(1, 0.93, 0.8), soft=6):
        l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = energy, color, math.radians(soft)
        o = bpy.data.objects.new("sun", l); o.rotation_euler = rad(rot); bpy.context.scene.collection.objects.link(o)

    def lamp(self, at, target, energy=2000, size=6, color=(1, 1, 1)):
        """Soft box, for rim and fill light. Energy grows with distance squared."""
        l = bpy.data.lights.new("lamp", "AREA"); l.energy, l.size, l.color = energy, size, color
        o = bpy.data.objects.new("lamp", l); o.location = at; o.visible_camera = False
        o.rotation_euler = (Vector(target) - Vector(at)).to_track_quat("-Z", "Y").to_euler(); bpy.context.scene.collection.objects.link(o)

    def render(self, samples=192):
        """renders/<name>.png, plus <name>_mask.png (hero groups only) if there are any."""
        sc = bpy.context.scene; r = sc.render
        r.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA"):
            try: p.compute_device_type = kind; break
            except TypeError: pass
        p.get_devices()
        for d in p.devices: d.use = d.type != "CPU"
        sc.cycles.device = "GPU"
        sc.cycles.samples, sc.cycles.use_denoising = (32 if DRAFT else samples), True
        sc.cycles.max_bounces, sc.cycles.sample_clamp_indirect = 6, 4
        sc.view_settings.view_transform = "Standard"
        r.resolution_x, r.resolution_y = self.w, self.h; r.resolution_percentage = 45 if DRAFT else 100
        r.image_settings.file_format = "PNG"
        r.film_transparent, r.image_settings.color_mode = False, "RGB"   # the scene before may have left its mask settings
        out = os.path.join(HERE, "renders", self.name + ("_draft" if DRAFT else ""))
        r.filepath = out + ".png"; bpy.ops.render.render(write_still=True)
        if self.heroes:
            keep = set()
            for h in self.heroes: keep |= {h, *h.children_recursive}
            for o in sc.objects:
                if o.type in ("MESH", "FONT") and o not in keep: o.hide_render = True
            r.film_transparent, sc.cycles.samples, sc.cycles.use_denoising = True, 8, False
            r.image_settings.color_mode = "RGBA"
            r.filepath = out + "_mask.png"; bpy.ops.render.render(write_still=True)
        print("DONE", out + ".png")
