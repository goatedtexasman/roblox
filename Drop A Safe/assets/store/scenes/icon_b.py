# python compose.py icon_b --outline 7
from mathutils import Vector
from artkit import Art
a = Art("icon_b", 1024, 1024)


def panic_face(face, look):
    """Uneven bulging eyes staring straight up, and a mouth stretched by the hands."""
    y = -0.7
    for x, z, s in ((-0.36, 0.89, 0.66), (0.35, 0.93, 0.56)):
        a.ball((s, 0.3, s * 1.18), (x, y, z), "white", finish="gloss")
        px, pz = x + 0.05, z + s * 0.31
        a.ball((s * 0.36, 0.14, s * 0.38), (px, y - 0.11, pz), "black", finish="gloss")
        a.ball(s * 0.12, (px - 0.05, y - 0.18, pz + 0.05), "white", detail=2)
    a.box((0.5, 0.16, 0.15), (-0.4, y - 0.05, 1.42), "black", (0, -24, 0), bevel=0.05)
    a.box((0.46, 0.16, 0.15), (0.4, y - 0.05, 1.4), "black", (0, 20, 0), bevel=0.05)
    a.ball((0.74, 0.16, 0.62), (0, y, 0.32), "darkred")
    a.box((0.4, 0.1, 0.12), (0, y - 0.07, 0.49), "white", bevel=0.03)
    a.ball((0.42, 0.12, 0.24), (0.02, y - 0.05, 0.15), "coral")


def scared_hair(style, c):
    """The mascot's messy hair, on a taller forehead (room for eyebrows), with taller spikes."""
    a.box((1.51, 1.41, 1.76), (0, 0, 0.9), "noob", bevel=0.34, segments=6)
    with a.group((0, 0, 0.47)):
        kit_hair("messy", c)
        for x, y, r, h in ((-0.5, 0, -30, 1.3), (0.02, 0.1, -4, 1.12), (0.5, 0.05, 30, 1.1)):
            with a.group((x, y, 1.4), (0, r, 0)): a.cyl(0.36, h, (0, 0, h / 2), c, top=0.05, sides=8, bevel=0.03)


def limb(p, q, w, color):
    p, q = Vector(p), Vector(q); d = q - p
    o = a.box((w, w, d.length), (p + q) / 2, color, bevel=0.15)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()


kit_hair = a._hair
a._face, a._hair = panic_face, scared_hair
a.sky("skyblue", "sky"); a.map(lambda n, x, y, z: n in ("Grass", "Meadow") or n in ("Hill", "Mountain") and y > 0, (0, 170, -6), scale=.6)
p = a.avatar((0, 0, 0), (0, 0, 8), shirt="red", head=(-12, 7, 0), lean=(-4, -5, 0), head_scale=2.1, hair_color="darkbrown", hero=True)
for h in p["hands"]:
    for o in h.parent.parent.parent.children_recursive: o.hide_render = True
a.stack.append(p["head"].parent)          # own arms: elbows out, hands squashing the cheeks
for s, up in ((-1, 0), (1, 0.15)):
    elbow = (s * 2.75, -1.0, 1.45 + up)
    limb((s * 1.0, 0, 1.55), elbow, 0.95, "red")
    limb(elbow, (s * 1.6, -1.2, 3.1 + up), 0.92, "noob")
a.stack.pop()
with a.group((0.25, -1.8, 9.5), (6, 14, 16), 0.62, hero=True): a.game_safe("Steel")
for x, z, w in ((-2.15, 11.9, 0.24), (-1.0, 13.3, 0.32), (3.75, 11.9, 0.24)):   # it is falling
    a.cyl(w, 5, (x, 2.8, z + 2.5), "white", top=w * 0.5, sides=16, bevel=0.1, glow=True)
a.sun((37, 0, 3), 4.3, soft=4)   # throws the shadow of the safe on the forehead
a.lamp((-5, -12, 4), (0, 0, 6), 190, 6)
a.lamp((7, 6, 6), (0, 0, 5), 350, 4)
a.lamp((-3, -9, 12), (0.4, 0, 11.5), 260, 3)
a.real_tower(("Site", "Candy", "Jungle", "Ice"), 44, (-85, 290, -4), (0, 0, 24), .5)
for x, z, t, k in ((-2.45, 7.0, 40, 0.5), (-2.95, 6.1, 62, 0.36), (2.75, 6.75, -48, 0.46)):   # sweat
    with a.group((x, -0.8, z), (0, -t, 0), k, hero=True):
        a.lathe([(0, -0.5), (0.35, -0.38), (0.5, 0), (0.36, 0.4), (0.12, 0.95), (0, 1.15)], (0, 0, 0), "skyblue", sides=20, finish="gloss")
a.camera((0, -15, 4.6), (0.1, 0, 8.95), 49, roll=-3)
a.render()
