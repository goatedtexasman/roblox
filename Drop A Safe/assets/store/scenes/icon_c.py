# python compose.py icon_c --outline 7
"""Loot reveal: the mascot, arm round their new best friend, the Solid Gold Toilet, in front of a burst Steel Safe."""
import math
import bpy
from mathutils import Matrix, Vector
from artkit import Art
import kit
a = Art("icon_c", 1024, 1024)
BACK, SHIRT, SKIN = "backdrop", "red", "noob"
kit.PALETTE["backdrop"], kit.PALETTE["horizon"] = "5B2BC4", "5F2CC3"   # ground, and the sky matched to the lit ground
G = -1.0   # ground


def limb(p, q, w, color):
    """Square arm piece from p to q."""
    p, q = Vector(p), Vector(q); d = q - p
    o = a.box((w, w, d.length + w * 0.5), (0, 0, 0), color, bevel=0.2)
    o.matrix_basis = Matrix.Translation((p + q) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()


def arm(shoulder, elbow, hand, w=1.5, sleeve=0.6):
    limb(shoulder, elbow, w * 1.06, SHIRT); h = Vector(elbow).lerp(Vector(hand), sleeve)
    limb(elbow, h, w, SHIRT); limb(h, hand, w * 0.92, SKIN)


def steel_safe(at, rot, scale):
    """The game's Steel Safe (../safes/items/Steel.py) with a round hole where the door was."""
    with a.group(at, rot, scale), a.group((0, 0, 2.8)):
        for x in (-1, 1): a.box((0.3, 4.2, 4.4), (x * 2.1, 0.05, 0), "steel", bevel=0.05)
        a.box((4.4, 0.3, 4.4), (0, 2.1, 0), "black", bevel=0)
        n = 48   # front plate: a square with a round hole
        ring = [(math.cos(math.tau * k / n), math.sin(math.tau * k / n)) for k in range(n)]
        for (c, s), (c2, s2) in zip(ring, ring[1:] + ring[:1]):
            k, k2 = 2.2 / max(abs(c), abs(s)), 2.2 / max(abs(c2), abs(s2))
            a.plate([(1.75 * c, 1.75 * s), (k * c, k * s), (k2 * c2, k2 * s2), (1.75 * c2, 1.75 * s2)], 0.3, (0, -2.1, 0), "steel", bevel=0)
        a.torus(1.78, 0.17, (0, -2.3, 0), "charcoal", rot=(90, 0, 0), sides=48)
        a.cyl(1.72, 0.1, (0, -1.0, 0), "black", rot=(90, 0, 0), sides=48, bevel=0)
        a.lathe([(1.72, -1.3), (1.72, 0)], (0, -1.0, 0), "charcoal", (90, 0, 0), sides=48)
        for z in (-2.1, 2.2): a.box((5.1, 5.0, 0.75), (0, 0.05, z), "darkgrey", bevel=0.18)
        for x in (-1, 1):
            for y in (-2.05, 2.15):
                a.box((0.75, 0.75, 4), (x * 2.13, y, 0), "darkgrey", bevel=0.12)
                a.cyl(0.55, 0.5, (x * 1.9, y * 0.9, -2.55), "charcoal", top=0.45, sides=16)
                for z in (-2.1, 2.2): a.ball(0.34, (x * 2.13, y + math.copysign(0.42, y), z), "lightgrey")
        for z in (-0.85, 0.95): a.cyl(0.24, 0.75, (-1.98, -2.62, z), "charcoal", sides=16)
        a.tube([(-1.0, 0.05, 2.4), (-0.9, 0.05, 2.95), (0, 0.05, 3.05), (0.9, 0.05, 2.95), (1.0, 0.05, 2.4)], 0.17, color="charcoal")


def steel_door(at, rot, scale):
    with a.group(at, rot, scale):
        r = (90, 0, 0)
        a.cyl(1.92, 0.5, (0, 0.2, 0), "charcoal", rot=r, sides=48, bevel=0.06)
        a.cyl(1.68, 0.5, (0, 0, 0), "lightgrey", rot=r, sides=48, bevel=0.14)
        a.cyl(1.2, 0.3, (0, -0.22, 0), "steel", rot=r, sides=40)
        for k in range(8):
            t = math.radians(45 * k + 22.5); a.ball(0.3, (1.42 * math.cos(t), -0.27, 1.42 * math.sin(t)), "darkgrey")
        a.cyl(0.2, 0.6, (0, -0.4, 0), "charcoal", rot=r, sides=16)
        a.torus(0.72, 0.14, (0, -0.6, 0), "red", rot=r, sides=32)
        for k in range(5):
            t = 72 * k + 12; c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
            a.cyl(0.1, 1.0, (0.55 * c, -0.6, 0.55 * s), "red", rot=(0, 90 - t, 0), sides=12)
            a.ball(0.34, (1.08 * c, -0.6, 1.08 * s), "red")
        a.ball((0.55, 0.4, 0.55), (0, -0.65, 0), "lightgrey")


# one plain colour behind, but neutral daylight on the subject
a.sky("white", "cream", 0.6)
t = bpy.context.scene.world.node_tree
out = next(n for n in t.nodes if n.type == "OUTPUT_WORLD"); lit = next(n for n in t.nodes if n.type == "BACKGROUND")
flat = t.nodes.new("ShaderNodeBackground"); flat.inputs["Color"].default_value = kit.linear(kit.rgb("horizon")) + [1]
mix, path = t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeLightPath")
t.links.new(path.outputs["Is Camera Ray"], mix.inputs[0]); t.links.new(lit.outputs[0], mix.inputs[1])
t.links.new(flat.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs["Surface"])
a.ground(BACK, G)
kit._bsdf(bpy.data.materials["matte_backdrop"]).inputs["Specular IOR Level"].default_value = 0

steel_safe((-0.5, 8.5, G), (0, 0, 14), 2.5)
steel_door((-6.6, 0.9, G + 3.1), (-14, 12, 14), 1.7)

with a.group((0.6, -0.5, 0.14), scale=1.14, hero=True):
    a.loot("Toilet", (-1.9, 0, G + 0.1), (4, -5, 12), 1.8)
    p = a.avatar((2.9, 0.8, G), (0, 0, -8), 1.6, shirt=SHIRT, skin=SKIN, face="grin", look=(-0.6, 0), lean=(4, -9, 0),
                 head=(4, -6, 0), head_scale=1.5, legs=((8, 0, 10), (-6, 12, 14)))
    for h in p["hands"]:   # the kit's arms cannot bend inward, so swap in our own
        for o in h.parent.parent.parent.children_recursive:
            if o.type == "MESH": o.hide_render = True; a.pieces.remove(o)
    arm((4.3, -0.2, 4.6), (3.1, -3.0, 2.6), (-0.6, -3.5, 1.9))
    arm((1.0, 1.9, 5.0), (-1.8, 3.2, 5.6), (-4.7, 1.3, 4.9), 1.4)

a.sun((50, 0, -30), 2.5)
a.lamp((-6, -16, 9), (1, 0, 4), 900, 8, (1, 0.96, 0.9))
a.lamp((9, 9, 14), (1, 0, 5), 700, 5)
a.camera((-0.6, -24, 10), (-0.6, 0, 4.8), 49.5, roll=-4)
a.render()
