# compose: python compose.py thumb_4_climb
import math, os, random
import bpy
from artkit import Art, HERE, rad
a = Art("thumb_4_climb")
R = random.Random(4)
SAFES = os.path.join(os.path.dirname(HERE), "safes", "blend")


def game_safe(id, at, rot=(0, 0, 0), scale=1):
    """The real in-game model, origin in the middle (feet at z -2.8)."""
    with bpy.data.libraries.load(os.path.join(SAFES, id + ".blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n == id or n.startswith(id + "_")]
    with a.group(at, rot, scale) as g:
        for o in dst.objects:
            a._place(o); o.location = (0, 0, 0)
            for m in o.data.materials:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED" and "glow" in m.name: n.inputs["Emission Strength"].default_value = 1.7
    return g


def drop(at, rot, s=1):
    with a.group(at, rot, s):
        a.lathe([(0, 0), (0.2, 0.06), (0.27, 0.25), (0.2, 0.48), (0.07, 0.75), (0, 0.85)], (0, 0, 0), "cyan", sides=16, finish="gloss")


a.sky(top="skyblue", low="sky", strength=1.0)
# ---- the real map, far below (moved out from under the tower so the target shows)
def keep(name, x, y, z):
    if name in ("PlazaWedge", "Hill", "Mountain", "Grass", "Meadow", "Path", "Garage", "Lamp", "Taxi", "CarRed", "HotDogStand", "IceCreamVan", "StallGreen"): return True
    return name.startswith(("Tree", "Base", "Garage", "Bush", "Rock"))
a.map(keep, (-150, 285, -200), (0, 0, 25), 1.15)

# ---- the top deck -------------------------------------------------------------------------
TURN = 36
CRACK = (-3.1, -0.6)
EDGE = (-6.1, 1.3)     # the corner of the deck
with a.group((*EDGE, 0), (0, 0, TURN)):
    a.real_tower(("Jungle", "Ice", "Disco", "Volcano", "Space"), 40, (28, -28, -200), decor=False, low=2)
# the floor cracks under the heavy foot
for ang, L in ((-34, 3.9), (-12, 2.4), (6, 4.6), (26, 2.8), (-62, 1.8)):
    x, y, t = CRACK[0], CRACK[1], math.radians(ang)
    for n in range(3):
        l = L / 3; t += R.choice((-1, 1)) * R.uniform(0.2, 0.45); w = 0.42 * (1 - n / 3.2)
        a.box((l * 1.15, w, 0.05), (x + math.cos(t) * l / 2, y + math.sin(t) * l / 2, 0.03 + n * 0.003), "black", (0, 0, math.degrees(t)), bevel=0)
        x += math.cos(t) * l; y += math.sin(t) * l

# ---- the hero ------------------------------------------------------------------------------
S = 1.46
LEAN = (-10, -11, 0)
HERO = (-4.6, 0, 0)
hero = a.avatar(HERO, (0, 0, -16), 1.12, shirt="red", pants="denim", skin="noob", hair="none", face="worry", look=(-0.4, -0.5), lean=LEAN,
                head=(-4, 8, 8), arms=((176, 24, 0), (176, 24, 0)), legs=((52, 26, 40), (-14, 14, 14)), head_scale=1.75)
hero["head"].location = (0, -1.2, 1.45)                    # squashed down between the shoulders
for h in hero["hands"]: h.parent.parent.parent.location.z = 2.05   # shrugged up
a.stack.append(hero["root"])
with a.group((0, 0, 2.05), LEAN):
    game_safe("Lava", (0.2, 3.0, 3.85 + 2.35 * S), (-14, 0, 8), S)
a.stack.pop()
a.stack.append(hero["head"])
# the mascot's hair, in front of the safe so the spikes still stand up
a.box((1.66, 1.5, 0.55), (0, 0.08, 1.35), "darkbrown", bevel=0.22)
a.box((1.66, 0.6, 1.1), (0, 0.52, 0.95), "darkbrown", bevel=0.2)
for x, q in ((-0.5, 25), (-0.05, 8), (0.45, -20)): a.box((0.6, 0.5, 0.45), (x, -0.62, 1.32), "darkbrown", (12, q, 0), bevel=0.14)
for x, z, q in ((-0.62, 1.78, -35), (0, 1.9, -5), (0.6, 1.78, 30)):
    a.cyl(0.38, 0.9, (x, -0.55, z), "darkbrown", (16, q, 0), top=0.05, sides=8, bevel=0.03)
a.box((0.8, 0.14, 0.4), (0, -0.7, 0.36), "black", bevel=0.06)
for x in (-0.27, -0.09, 0.09, 0.27):
    for z in (0.28, 0.44): a.box((0.16, 0.12, 0.14), (x, -0.75, z), "white", bevel=0.03)
for x in (-1, 1): a.ball((0.36, 0.1, 0.26), (x * 0.56, -0.68, 0.5), "coral")
drop((-0.62, -0.75, 0.75), (0, 10, 0), 0.4)
drop((-1.75, -0.9, 0.1), (0, -100, 0), 0.95); drop((-1.5, -1.0, -0.6), (0, -125, 0), 0.7)
drop((1.95, -0.9, 0.35), (0, 80, 0), 1.0); drop((1.6, -1.0, -0.5), (0, 120, 0), 0.7)
a.stack.pop()

# ---- the beginner ---------------------------------------------------------------------------
kid = a.avatar((2.5, -3.0, 0), (0, 0, -34), 1.15, shirt="teal", pants="navy", skin="potato", hair="ponytail", hair_color="black", face="scream", head_scale=1.35,
               look=(-0.8, 0.45), lean=(-8, 0, 0), head=(-14, 8, -14), arms=((52, -9, 30), (52, -9, 30)), legs=((6, 4, 0), (-6, 6, 0)))
a.stack.append(kid["root"])
game_safe("Rusty", (0, -1.95, 3.35), (0, 0, 10), 0.34)
a.stack.pop()

# ---- light, camera ---------------------------------------------------------------------------
a.sun((50, 0, -30), 3.6)
a.lamp((-6, -20, 5), (-3, 0, 9), 3200, 9, (1, 0.95, 0.88))
a.lamp((-18, 10, 14), (-3, 1, 8), 2500, 5, (1, 0.7, 0.4))
a.lamp((-4, -5, 1), (-4.5, 0, 6), 160, 3, (1, 0.5, 0.2))
a.camera((-4.4, -19.5, 14.3), (-3.7, 0, 5.95), 25.5, roll=-3)
a.render()
